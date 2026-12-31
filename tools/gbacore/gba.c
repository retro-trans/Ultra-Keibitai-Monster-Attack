/* Minimal headless GBA core for translation testing. No audio output.
   HLE BIOS, scanline renderer, breakpoints and watchpoints. Built as a DLL,
   driven by tools/emu.py. Not cycle accurate: final checks use Mednafen. */
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
typedef int8_t s8; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;
#define API __declspec(dllexport)
static u8 rom[0x2000000]; static u8 bios[0x4000];
typedef struct {
  u32 r[16]; u32 cpsr; u32 bank[6][2]; u32 spsr[6]; u32 fiq[5], usr[5];
  u8 ew[0x40000], iw[0x8000], io[0x400], pal[0x400], vram[0x18000], oam[0x400], flash[0x20000];
  int halted, waiting; s32 cyc; int line, hb; u32 frame;
  u32 tcnt[4], tacc[4]; u32 dsa[4], dda[4], dct[4];
  s32 rx[2], ry[2]; int fstate, fcmd; u16 keys;
} St;
static St S;
static u32 fb[240*160];
/* debug */
#define NBP 256
static u32 bps[NBP]; static int nbp; static u32 stophit; static int skipbp;
typedef struct { u32 lo, hi; int rw; } WP; static WP wps[16]; static int nwp;
typedef struct { u32 pc, addr, val, rw, lr, frame; } WL; static WL wlog[65536]; static int nwl;
static u32 ring[4096]; static u32 ringp;
#define N 0x80000000u
#define Z 0x40000000u
#define C 0x20000000u
#define V 0x10000000u
#define T 0x20u
#define R S.r
#define IO16(a) (*(u16*)(S.io+(a)))
#define IO32(a) (*(u32*)(S.io+(a)))
static u32 curpc;
static void dma_run(int ch);
static int bidx(u32 m){switch(m&31){case 17:return 1;case 18:return 2;case 19:return 3;case 23:return 4;case 27:return 5;}return 0;}
static void setmode(u32 m){int a=bidx(S.cpsr),b=bidx(m);
  if(a!=b){S.bank[a][0]=R[13];S.bank[a][1]=R[14];
    if(a==1){memcpy(S.fiq,R+8,20);memcpy(R+8,S.usr,20);} if(b==1){memcpy(S.usr,R+8,20);memcpy(R+8,S.fiq,20);}
    R[13]=S.bank[b][0];R[14]=S.bank[b][1];}
  S.cpsr=(S.cpsr&~31u)|(m&31);}
static void setcpsr(u32 v){setmode(v);S.cpsr=v|0x10;}
static inline u32 vaddr(u32 a){a&=0x1ffff;if(a>=0x18000)a-=0x8000;return a;}
static void wl(u32 a,u32 v,int rw){for(int i=0;i<nwp;i++)if((wps[i].rw&rw)&&a>=wps[i].lo&&a<wps[i].hi&&nwl<65536){WL w={curpc,a,v,rw,R[14],S.frame};wlog[nwl++]=w;}}
static u8 flash_r(u32 a){a&=0xffff;if(S.fstate==9){return a==0?0x32:a==1?0x1b:0;}return S.flash[a];}
static void flash_w(u32 a,u8 v){a&=0xffff;
  if(S.fcmd==0xA0){S.flash[a]=v;S.fcmd=0;S.fstate=0;return;}
  if(a==0x5555&&v==0xAA){S.fstate=(S.fstate==9)?19:1;return;}
  if(a==0x2AAA&&v==0x55&&(S.fstate==1||S.fstate==19)){S.fstate=2;return;}
  if(S.fstate==2){
    if(v==0x90){S.fstate=9;return;} if(v==0xF0){S.fstate=0;S.fcmd=0;return;}
    if(v==0x80){S.fcmd=0x80;S.fstate=0;return;} if(v==0xA0){S.fcmd=0xA0;S.fstate=0;return;}
    if(v==0x10&&S.fcmd==0x80){memset(S.flash,0xff,0x10000);S.fcmd=0;S.fstate=0;return;}
    if(v==0x30&&S.fcmd==0x80){memset(S.flash+(a&0xf000),0xff,0x1000);S.fcmd=0;S.fstate=0;return;}
  }
  if(v==0xF0){S.fstate=0;S.fcmd=0;}}
static u16 io_r16(u32 a){a&=0x3fe;
  switch(a){case 4:return (IO16(4)&~7)|(S.line>=160&&S.line<227?1:0)|(S.hb?2:0)|(S.line==(IO16(4)>>8)?4:0);
  case 6:return S.line; case 0x130:return S.keys^0x3ff;
  case 0x100:case 0x104:case 0x108:case 0x10c:return S.tcnt[(a-0x100)>>2];
  case 0xa0:case 0xa2:case 0xa4:case 0xa6:return 0;}
  return IO16(a);}
static void io_w16(u32 a,u16 v){a&=0x3fe;
  if(a==0x202){IO16(a)&=~v;return;} if(a==6||a==0x130)return;
  if(a==4){IO16(4)=v&0xff38;return;}
  if(a>=0x100&&a<0x110){int t=(a-0x100)>>2;if(a&2){if((v&0x80)&&!(IO16(a)&0x80)){S.tcnt[t]=IO16(a-2);S.tacc[t]=0;}IO16(a)=v;}else IO16(a)=v;return;}
  if(a==0xba||a==0xc6||a==0xd2||a==0xde){int c=(a-0xba)/12;u16 o=IO16(a);IO16(a)=v;
    if((v&0x8000)&&!(o&0x8000)){S.dsa[c]=IO32(0xb0+c*12);S.dda[c]=IO32(0xb4+c*12);S.dct[c]=IO16(0xb8+c*12);if(!((v>>12)&3))dma_run(c);}return;}
  IO16(a)=v;
  if(a>=0x28&&a<0x30){int k=(a-0x28)&4;*(k?&S.ry[0]:&S.rx[0])=((s32)(IO32(0x28+k)<<4))>>4;}
  if(a>=0x38&&a<0x40){int k=(a-0x38)&4;*(k?&S.ry[1]:&S.rx[1])=((s32)(IO32(0x38+k)<<4))>>4;}
  if(a==0x128&&(v&0x80)){IO16(0x128)&=~0x80;IO32(0x120)=0xffffffff;if(v&0x4000)IO16(0x202)|=0x80;}
}
static u32 rd(u32 a,int n){ /* n=1,2,4 aligned */
  u8*p;switch(a>>24){case 0:p=bios+(a&0x3fff);break;case 2:p=S.ew+(a&0x3ffff);break;case 3:p=S.iw+(a&0x7fff);break;
  case 4:if((a&0xffffff)>=0x400)return 0;if(n==4)return io_r16(a)|(io_r16(a+2)<<16);if(n==2)return io_r16(a);return (io_r16(a&~1)>>((a&1)*8))&0xff;
  case 5:p=S.pal+(a&0x3ff);break;case 6:p=S.vram+vaddr(a);break;case 7:p=S.oam+(a&0x3ff);break;
  case 8:case 9:case 10:case 11:case 12:case 13:p=rom+(a&0x1ffffff);break;
  case 14:case 15:return flash_r(a)*(n==1?1:n==2?0x101:0x1010101u);default:return 0;}
  return n==4?*(u32*)p:n==2?*(u16*)p:*p;}
static void wr(u32 a,u32 v,int n){
  u8*p;switch(a>>24){case 2:p=S.ew+(a&0x3ffff);break;case 3:p=S.iw+(a&0x7fff);break;
  case 4:if((a&0xffffff)>=0x400)return;if(n==4){io_w16(a,v);io_w16(a+2,v>>16);}else if(n==2)io_w16(a,v);
    else{u32 b=a&0x3fe;if(b==0x202){io_w16(b,(v&0xff)<<((a&1)*8));}else if((a&0x3ff)==0x301){S.halted=1;}else{u16 o=IO16(b);io_w16(b,(a&1)?(o&0xff)|(v<<8):(o&0xff00)|(v&0xff));}}return;
  case 5:p=S.pal+(a&0x3ff);if(n==1){p=S.pal+(a&0x3fe);v=(v&0xff)*0x101;n=2;}break;
  case 6:p=S.vram+vaddr(a);if(n==1){if(vaddr(a)>=((IO16(0)&7)>=3?0x14000:0x10000))return;p=S.vram+vaddr(a&~1u);v=(v&0xff)*0x101;n=2;}break;
  case 7:if(n==1)return;p=S.oam+(a&0x3ff);break;
  case 14:case 15:flash_w(a,v);return;default:return;}
  if(n==4)*(u32*)p=v;else if(n==2)*(u16*)p=v;else *p=v;}
static u32 L32(u32 a){u32 v=rd(a&~3u,4);if(nwp)wl(a,v,1);int s=(a&3)*8;S.cyc+=3;return s?(v>>s)|(v<<(32-s)):v;}
static u32 L16(u32 a){u32 v=rd(a&~1u,2);if(nwp)wl(a,v,1);S.cyc+=2;return (a&1)?(v>>8)|(v<<24):v;}
static u32 L8(u32 a){u32 v=rd(a,1);if(nwp)wl(a,v,1);S.cyc+=2;return v;}
static void W32(u32 a,u32 v){if(nwp)wl(a,v,2);S.cyc+=3;wr(a&~3u,v,4);}
static void W16(u32 a,u32 v){if(nwp)wl(a,v&0xffff,2);S.cyc+=2;wr(a&~1u,v&0xffff,2);}
static void W8(u32 a,u32 v){if(nwp)wl(a,v&0xff,2);S.cyc+=2;wr(a,v&0xff,1);}
static void dma_run(int c){u16 ct=IO16(0xba+c*12);u32 n=S.dct[c];if(!n)n=c==3?0x10000:0x4000;
  int w=(ct&0x400)?4:2;int sm=(ct>>7)&3,dm=(ct>>5)&3;int tm=(ct>>12)&3;
  if(tm==3&&(c==1||c==2))return;
  u32 s=S.dsa[c]&~(w-1),d=S.dda[c]&~(w-1);
  u32 op=curpc;
  while(n--){u32 v=rd(s,w);if(nwp){curpc=0xD0000000|c;wl(s,v,1);wl(d,v,2);}wr(d,v,w);s+=sm==0?w:sm==1?-w:0;d+=(dm==0||dm==3)?w:dm==1?-w:0;S.cyc+=2;}
  curpc=op;S.dsa[c]=s;S.dda[c]=d;
  if(ct&0x4000)IO16(0x202)|=0x100<<c;
  if((ct&0x200)&&tm){S.dct[c]=IO16(0xb8+c*12);if(dm==3)S.dda[c]=IO32(0xb4+c*12);}else IO16(0xba+c*12)&=0x7fff;}
static void dma_ev(int tm){for(int c=0;c<4;c++){u16 ct=IO16(0xba+c*12);if((ct&0x8000)&&((ct>>12)&3)==tm)dma_run(c);}}
/* ---- PPU ---- */
static u16 bgl[4][240];static u16 obl[240];static u8 obp[240],obt[240],obw[240];
#define TR 0x8000
static void text_bg(int b){u16 ct=IO16(8+b*2);int hs=IO16(0x10+b*4)&511,vs=IO16(0x12+b*4)&511;int y=S.line;u16 mz=IO16(0x4c);
  int mh=1,mv=1;if(ct&0x40){mh=(mz&15)+1;mv=((mz>>4)&15)+1;y-=y%mv;}
  y=(y+vs)&511;u32 cb=((ct>>2)&3)*0x4000,sb=((ct>>8)&31)*0x800;int sz=ct>>14;int H=(sz&2)?512:256,W=(sz&1)?512:256;y&=H-1;
  for(int i=0;i<240;i++){int x=((i-i%mh)+hs)&(W-1);u32 m=sb;if(x>=256)m+=0x800;if(y>=256)m+=(sz==3)?0x1000:0x800;
    u16 e=*(u16*)(S.vram+((m+((y&255)>>3)*64+((x&255)>>3)*2)&0xffff));int px=x&7,py=y&7;if(e&0x400)px=7-px;if(e&0x800)py=7-py;int c;
    if(ct&0x80){u32 a=cb+(e&1023)*64+py*8+px;c=a<0x10000?S.vram[a]:0;}else{u32 a=cb+(e&1023)*32+py*4+px/2;c=a<0x10000?(S.vram[a]>>((px&1)*4))&15:0;if(c)c+=(e>>12)*16;}
    bgl[b][i]=c?((u16*)S.pal)[c]&0x7fff:TR;}}
static void aff_bg(int b){int k=b-2;u16 ct=IO16(8+b*2);s16 pa=IO16(0x20+k*16),pc=IO16(0x24+k*16);s32 x=S.rx[k],y=S.ry[k];int mode=IO16(0)&7;
  int sz=128<<(ct>>14);u32 cb=((ct>>2)&3)*0x4000,sb=((ct>>8)&31)*0x800;
  for(int i=0;i<240;i++,x+=pa,y+=pc){int tx=x>>8,ty=y>>8;u16 o=TR;
    if(mode<3){if(ct&0x2000){tx&=sz-1;ty&=sz-1;}if(tx>=0&&ty>=0&&tx<sz&&ty<sz){int t=S.vram[(sb+(ty>>3)*(sz>>3)+(tx>>3))&0xffff];int c=S.vram[(cb+t*64+(ty&7)*8+(tx&7))&0xffff];if(c)o=((u16*)S.pal)[c]&0x7fff;}}
    else if(mode==3){if(tx>=0&&ty>=0&&tx<240&&ty<160)o=((u16*)S.vram)[ty*240+tx]&0x7fff;}
    else if(mode==4){if(tx>=0&&ty>=0&&tx<240&&ty<160){int c=S.vram[((IO16(0)&16)?0xa000:0)+ty*240+tx];if(c)o=((u16*)S.pal)[c]&0x7fff;}}
    else if(tx>=0&&ty>=0&&tx<160&&ty<128)o=((u16*)(S.vram+((IO16(0)&16)?0xa000:0)))[ty*160+tx]&0x7fff;
    bgl[b][i]=o;}}
static const u8 OW[3][4]={{8,16,32,64},{16,32,32,64},{8,8,16,32}},OH[3][4]={{8,16,32,64},{8,8,16,32},{16,32,32,64}};
static void objs(void){for(int i=0;i<240;i++){obl[i]=TR;obp[i]=4;obt[i]=0;obw[i]=0;}
  if(!(IO16(0)&0x1000))return;int d1=IO16(0)&0x40;int bm=(IO16(0)&7)>=3;
  for(int n=0;n<128;n++){u16*o=(u16*)(S.oam+n*8);int af=o[0]&0x100;if(!af&&(o[0]&0x200))continue;int sh=o[0]>>14,md=(o[0]>>10)&3;if(sh==3||md==3)continue;
    int w=OW[sh][o[1]>>14],h=OH[sh][o[1]>>14];int bw=w,bh=h;if(af&&(o[0]&0x200)){bw*=2;bh*=2;}
    int y=o[0]&255;if(y>=160)y-=256;int l=S.line-y;if(l<0||l>=bh)continue;int x=o[1]&511;if(x>=240)x-=512;
    int c8=o[0]&0x2000,tn=o[2]&1023,pr=(o[2]>>10)&3,pl=o[2]>>12;s16 pa=256,pb=0,pc=0,pd=256;
    if(af){int g=((o[1]>>9)&31)*32;pa=*(s16*)(S.oam+g+6);pb=*(s16*)(S.oam+g+14);pc=*(s16*)(S.oam+g+22);pd=*(s16*)(S.oam+g+30);}
    for(int i=0;i<bw;i++){int sx=x+i;if(sx<0||sx>=240)continue;int tx,ty;
      if(af){int dx=i-bw/2,dy=l-bh/2;tx=((pa*dx+pb*dy)>>8)+w/2;ty=((pc*dx+pd*dy)>>8)+h/2;if(tx<0||ty<0||tx>=w||ty>=h)continue;}
      else{tx=(o[1]&0x1000)?w-1-i:i;ty=(o[1]&0x2000)?h-1-l:l;}
      int t=tn;u32 a;int c;int st=c8?2:1;if(c8&&!d1)t&=~1;
      t+=(ty>>3)*(d1?(w>>3)*st:32)+(tx>>3)*st;t&=1023;if(bm&&t<512)continue;
      if(c8){a=0x10000+t*32+(ty&7)*8+(tx&7);c=a<0x18000?S.vram[a]:0;}else{a=0x10000+t*32+(ty&7)*4+(tx&7)/2;c=(S.vram[a]>>((tx&1)*4))&15;if(c)c+=pl*16;}
      if(!c)continue;if(md==2){obw[sx]=1;continue;}
      if(pr<obp[sx]||(obl[sx]&TR)){obl[sx]=((u16*)S.pal)[256+c]&0x7fff;obp[sx]=pr;obt[sx]=md==1;}}}}
static int inw(int v,int lo,int hi){return lo<=hi?(v>=lo&&v<hi):(v>=lo||v<hi);}
static u16 mix(u16 a,u16 b,int ea,int eb){int o=0;for(int s=0;s<15;s+=5){int c=(((a>>s)&31)*ea+((b>>s)&31)*eb)>>4;if(c>31)c=31;o|=c<<s;}return o;}
static void render(void){int y=S.line;u16 dc=IO16(0);int mode=dc&7;u32*out=fb+y*240;
  if(dc&0x80){for(int i=0;i<240;i++)out[i]=0xffffffff;return;}
  int en=(dc>>8)&15;if(mode==1)en&=7;if(mode==2)en&=12;if(mode>=3)en&=4;
  for(int b=0;b<4;b++)if(en>>b&1){if(mode==0||(mode==1&&b<2))text_bg(b);else aff_bg(b);}
  objs();u16 bd=*(u16*)S.pal&0x7fff;u16 bc=IO16(0x50);int ea=IO16(0x52)&31,eb=(IO16(0x52)>>8)&31,ey=IO16(0x54)&31;if(ea>16)ea=16;if(eb>16)eb=16;if(ey>16)ey=16;
  int win=dc&0xe000;int w0=0,w1=0;if(dc&0x2000)w0=inw(y,IO16(0x44)>>8,IO16(0x44)&255);if(dc&0x4000)w1=inw(y,IO16(0x46)>>8,IO16(0x46)&255);
  int ord[4],no=0;for(int p=0;p<4;p++)for(int b=0;b<4;b++)if((en>>b&1)&&(IO16(8+b*2)&3)==p)ord[no++]=b;
  for(int i=0;i<240;i++){int m=63;if(win){if(w0&&inw(i,IO16(0x40)>>8,IO16(0x40)&255))m=IO16(0x48)&63;else if(w1&&inw(i,IO16(0x42)>>8,IO16(0x42)&255))m=(IO16(0x48)>>8)&63;else if((dc&0x8000)&&obw[i])m=(IO16(0x4a)>>8)&63;else m=IO16(0x4a)&63;}
    u16 c1=bd,c2=bd;int l1=5,l2=5,n=0;int od=(m&16)&&!(obl[i]&TR);
    for(int k=0;k<=no&&n<2;k++){int b=k<no?ord[k]:-1;int p=b>=0?(IO16(8+b*2)&3):4;
      if(od&&obp[i]<=p){if(!n){c1=obl[i];l1=4;}else{c2=obl[i];l2=4;}n++;od=0;if(n==2)break;}
      if(b>=0&&(m>>b&1)&&!(bgl[b][i]&TR)){if(!n){c1=bgl[b][i];l1=b;}else{c2=bgl[b][i];l2=b;}n++;}}
    int fx=(bc>>6)&3;u16 c=c1;
    if(l1==4&&obt[i]&&(bc>>(8+l2)&1))c=mix(c1,c2,ea,eb);
    else if((m&32)&&(bc>>l1&1)){if(fx==1){if(bc>>(8+l2)&1)c=mix(c1,c2,ea,eb);}else if(fx==2)c=mix(c1,0x7fff,16-ey,ey);else if(fx==3)c=mix(c1,0,16-ey,0);}
    int r=c&31,g=(c>>5)&31,bl=(c>>10)&31;out[i]=0xff000000|((bl<<3|bl>>2)<<16)|((g<<3|g>>2)<<8)|(r<<3|r>>2);}
}
/* ---- BIOS HLE ---- */
static void lz(int vr){u32 s=R[0],d=R[1];u32 h=rd(s&~3u,4);s+=4;u32 n=h>>8;u8*b=malloc(n+32);u32 p=0;
  while(p<n){u8 f=rd(s++,1);for(int i=0;i<8&&p<n;i++,f<<=1){if(f&0x80){u8 x=rd(s++,1),y=rd(s++,1);int l=(x>>4)+3,o=((x&15)<<8|y)+1;while(l--&&p<n){b[p]=(int)p-o>=0?b[p-o]:0;p++;}}else b[p++]=rd(s++,1);}}
  if(nwp){wl(R[0],n,1);for(u32 i=0;i<n;i+=2)wl(d+i,b[i],2);}
  if(vr)for(u32 i=0;i<n;i+=2)wr(d+i,b[i]|(i+1<n?b[i+1]<<8:0),2);else for(u32 i=0;i<n;i++)wr(d+i,b[i],1);
  R[0]=s;R[1]=d+n;S.cyc+=n*4;free(b);}
static void rl(int vr){u32 s=R[0],d=R[1];u32 n=rd(s&~3u,4)>>8;s+=4;u8*b=malloc(n+256);u32 p=0;while(p<n){u8 f=rd(s++,1);int l=f&0x7f;if(f&0x80){u8 v=rd(s++,1);l+=3;while(l--&&p<n)b[p++]=v;}else{l++;while(l--&&p<n)b[p++]=rd(s++,1);}}
  if(vr)for(u32 i=0;i<n;i+=2)wr(d+i,b[i]|(i+1<n?b[i+1]<<8:0),2);else for(u32 i=0;i<n;i++)wr(d+i,b[i],1);free(b);}
static void huff(void){u32 s=R[0],d=R[1];u32 h=rd(s,4);int bits=h&15;u32 n=h>>8;u32 tree=s+4;u32 tl=(rd(tree,1)+1)*2;u32 p=tree+tl;u32 root=tree+1,nd=root;u32 acc=0;int ab=0;u32 w=0;
  while(w<n){u32 v=rd(p,4);p+=4;for(int i=31;i>=0&&w<n;i--){int b=v>>i&1;u8 t=rd(nd,1);u32 nx=(nd&~1u)+((t&63)+1)*2+b;int leaf=b?(t&0x40):(t&0x80);if(leaf){acc|=(u32)rd(nx,1)<<ab;ab+=bits;nd=root;if(ab>=32){wr(d+w,acc,4);w+=4;acc=0;ab=0;}}else nd=nx;}}}
static u32 isq(u32 v){return (u32)sqrt((double)v);}
static void swi(u32 n,u32 back){switch(n){
  case 0:R[15]=0x8000000;break; case 1:break;
  case 2:case 3:S.halted=1;break;
  case 5:R[0]=1;R[1]=1; /* fallthrough */
  case 4:{u16 f=*(u16*)(S.iw+0x7ff8);if(!S.waiting&&(R[0]&1))f&=~R[1];S.waiting=1;IO16(0x208)=1;
    if(f&R[1]){f&=~R[1];S.waiting=0;}else{S.halted=1;R[15]=back;if(n==5)R[0]=0;} *(u16*)(S.iw+0x7ff8)=f;break;}
  case 6:case 7:{s32 a=R[0],b=R[1];if(n==7){s32 t=a;a=b;b=t;}if(!b)break;s32 q=(s32)((s64)a/b);R[0]=q;R[1]=(s32)((s64)a%b);R[3]=q<0?-q:q;S.cyc+=60;break;}
  case 8:R[0]=isq(R[0]);break;
  case 9:{s32 t=(s16)R[0];R[0]=(u32)(s32)(s16)lround(atan(t/16384.0)/M_PI*32768.0);break;}
  case 10:{s16 x=R[0],y=R[1];double a=atan2(y,x);if(a<0)a+=2*M_PI;R[0]=((u32)lround(a/(2*M_PI)*65536.0))&0xffff;break;}
  case 11:{u32 s=R[0],d=R[1],c=R[2];u32 k=c&0x1fffff;int w=(c&(1<<26))?4:2;s&=~(w-1);d&=~(w-1);u32 v=rd(s,w);for(u32 i=0;i<k;i++){if(!(c&(1<<24))){v=rd(s,w);if(nwp)wl(s,v,1);s+=w;}if(nwp)wl(d,v,2);wr(d,v,w);d+=w;}S.cyc+=k*4;break;}
  case 12:{u32 s=R[0]&~3u,d=R[1]&~3u,c=R[2];u32 k=((c&0x1fffff)+7)&~7u;u32 v=rd(s,4);for(u32 i=0;i<k;i++){if(!(c&(1<<24))){v=rd(s,4);if(nwp)wl(s,v,1);s+=4;}if(nwp)wl(d,v,2);wr(d,v,4);d+=4;}S.cyc+=k*2;break;}
  case 14:{u32 s=R[0],d=R[1];for(u32 i=0;i<R[2];i++,s+=20,d+=16){s32 cx=rd(s,4),cy=rd(s+4,4);s16 dx=rd(s+8,2),dy=rd(s+10,2),sx=rd(s+12,2),sy=rd(s+14,2);double a=(rd(s+16,2)>>8)/128.0*M_PI;s16 pa=sx*cos(a),pb=-sx*sin(a),pc=sy*sin(a),pd=sy*cos(a);wr(d,(u16)pa,2);wr(d+2,(u16)pb,2);wr(d+4,(u16)pc,2);wr(d+6,(u16)pd,2);wr(d+8,cx-(pa*dx+pb*dy),4);wr(d+12,cy-(pc*dx+pd*dy),4);}break;}
  case 15:{u32 s=R[0],d=R[1],o=R[3];for(u32 i=0;i<R[2];i++,s+=8){s16 sx=rd(s,2),sy=rd(s+2,2);double a=(rd(s+4,2)>>8)/128.0*M_PI;s16 v[4]={sx*cos(a),-sx*sin(a),sy*sin(a),sy*cos(a)};for(int k=0;k<4;k++){wr(d,(u16)v[k],2);d+=o;}}break;}
  case 16:{u32 s=R[0],d=R[1],i=R[2];int len=rd(i,2),sb=rd(i+2,1),db=rd(i+3,1);u32 of=rd(i+4,4);int z=of>>31;of&=0x7fffffff;u32 acc=0;int ab=0;while(len--){u8 b=rd(s++,1);for(int k=0;k<8;k+=sb){u32 v=(b>>k)&((1<<sb)-1);if(v||z)v+=of;acc|=v<<ab;ab+=db;if(ab>=32){wr(d,acc,4);d+=4;acc=0;ab=0;}}}break;}
  case 17:lz(0);break;case 18:lz(1);break;case 19:huff();break;case 20:rl(0);break;case 21:rl(1);break;
  default:break;}}
/* ---- CPU ---- */
static int cond(u32 c){u32 f=S.cpsr;switch(c){case 0:return !!(f&Z);case 1:return !(f&Z);case 2:return !!(f&C);case 3:return !(f&C);case 4:return !!(f&N);case 5:return !(f&N);case 6:return !!(f&V);case 7:return !(f&V);
  case 8:return (f&C)&&!(f&Z);case 9:return !(f&C)||(f&Z);case 10:return !(f&N)==!(f&V);case 11:return !(f&N)!=!(f&V);case 12:return !(f&Z)&&(!(f&N)==!(f&V));case 13:return (f&Z)||(!(f&N)!=!(f&V));}return 1;}
static void nz(u32 v){S.cpsr=(S.cpsr&~(N|Z))|(v&N)|(v?0:Z);}
static void fc(int c){S.cpsr=c?S.cpsr|C:S.cpsr&~C;}
static u32 add(u32 a,u32 b,u32 ci,int s){u64 t=(u64)a+b+ci;u32 r=t;if(s){nz(r);fc(t>>32);S.cpsr=(~(a^b)&(a^r)&N)?S.cpsr|V:S.cpsr&~V;}return r;}
static u32 sub(u32 a,u32 b,int s){return add(a,~b,1,s);}
static u32 sh(u32 v,int t,u32 n,int imm,int*co){ /* co in: current carry */
  if(imm&&n==0){if(t==0)return v;if(t==3){int c=v&1;v=(v>>1)|((u32)*co<<31);*co=c;return v;}n=32;}
  if(n==0)return v;
  switch(t){case 0:if(n<32){*co=v>>(32-n)&1;return v<<n;}*co=n==32?v&1:0;return 0;
  case 1:if(n<32){*co=v>>(n-1)&1;return v>>n;}*co=n==32?v>>31:0;return 0;
  case 2:if(n<32){*co=(s32)v>>(n-1)&1;return (s32)v>>n;}*co=v>>31;return (s32)v>>31;
  default:n&=31;if(!n){*co=v>>31;return v;}*co=v>>(n-1)&1;return (v>>n)|(v<<(32-n));}}
static void thumb(void){u32 pc=R[15];u16 o=rd(pc,2);R[15]=pc+2;u32 P=pc+4;
#define RD R[o&7]
#define RS R[(o>>3)&7]
#define RN R[(o>>6)&7]
#define R8 R[(o>>8)&7]
  switch(o>>12){
  case 0:case 1:if((o>>11)==3){u32 b=(o&0x400)?(u32)((o>>6)&7):RN;u32 a=RS;RD=(o&0x200)?sub(a,b,1):add(a,b,0,1);}
    else{int c=!!(S.cpsr&C);u32 r=sh(RS,o>>11,(o>>6)&31,1,&c);RD=r;nz(r);fc(c);}break;
  case 2:case 3:{u32 i=o&255;switch((o>>11)&3){case 0:R8=i;nz(i);break;case 1:sub(R8,i,1);break;case 2:R8=add(R8,i,0,1);break;case 3:R8=sub(R8,i,1);}break;}
  case 4:if(o&0x800){R8=L32((P&~3u)+(o&255)*4);break;}
    if(o&0x400){int d=(o&7)|((o>>4)&8),s=(o>>3)&15;u32 v=s==15?P:R[s];switch((o>>8)&3){case 0:{u32 a=d==15?P:R[d];R[d]=a+v;if(d==15)R[15]&=~1u;break;}case 1:sub(d==15?P:R[d],v,1);break;case 2:R[d]=v;if(d==15)R[15]&=~1u;break;
      case 3:if(v&1){R[15]=v&~1u;}else{S.cpsr&=~T;R[15]=v&~3u;}S.cyc+=2;break;}break;}
    {u32 a=RD,b=RS,r;int c=!!(S.cpsr&C);switch((o>>6)&15){case 0:r=RD=a&b;nz(r);break;case 1:r=RD=a^b;nz(r);break;case 2:r=RD=sh(a,0,b&255,0,&c);nz(r);fc(c);break;case 3:r=RD=sh(a,1,b&255,0,&c);nz(r);fc(c);break;case 4:r=RD=sh(a,2,b&255,0,&c);nz(r);fc(c);break;
      case 5:RD=add(a,b,c,1);break;case 6:RD=add(a,~b,c,1);break;case 7:r=RD=sh(a,3,b&255,0,&c);nz(r);fc(c);break;case 8:nz(a&b);break;case 9:RD=sub(0,b,1);break;case 10:sub(a,b,1);break;case 11:add(a,b,0,1);break;case 12:r=RD=a|b;nz(r);break;case 13:r=RD=a*b;nz(r);S.cyc+=2;break;case 14:r=RD=a&~b;nz(r);break;case 15:r=RD=~b;nz(r);}}break;
  case 5:{u32 a=RS+RN;switch((o>>9)&7){case 0:W32(a,RD);break;case 1:W16(a,RD);break;case 2:W8(a,RD);break;case 3:RD=(s32)(s8)L8(a);break;case 4:RD=L32(a);break;case 5:RD=L16(a);break;case 6:RD=L8(a);break;case 7:RD=(a&1)?(s32)(s8)L8(a):(s32)(s16)L16(a);}break;}
  case 6:{u32 a=RS+((o>>6)&31)*4;if(o&0x800)RD=L32(a);else W32(a,RD);break;}
  case 7:{u32 a=RS+((o>>6)&31);if(o&0x800)RD=L8(a);else W8(a,RD);break;}
  case 8:{u32 a=RS+((o>>6)&31)*2;if(o&0x800)RD=L16(a);else W16(a,RD);break;}
  case 9:{u32 a=R[13]+(o&255)*4;if(o&0x800)R8=L32(a);else W32(a,R8);break;}
  case 10:R8=((o&0x800)?R[13]:(P&~3u))+(o&255)*4;break;
  case 11:if((o&0xf00)==0){R[13]+=(o&0x80)?-(s32)((o&127)*4):(o&127)*4;break;}
    if((o&0x600)==0x400){if(o&0x800){u32 a=R[13];for(int i=0;i<8;i++)if(o>>i&1){R[i]=L32(a);a+=4;}if(o&0x100){R[15]=L32(a)&~1u;a+=4;}R[13]=a;}
      else{int n=0;for(int i=0;i<9;i++)n+=o>>i&1;u32 a=R[13]-n*4;R[13]=a;for(int i=0;i<8;i++)if(o>>i&1){W32(a,R[i]);a+=4;}if(o&0x100)W32(a,R[14]);}}break;
  case 12:{int b=(o>>8)&7;u32 a=R[b];int inl=o>>b&1;if(o&0x800){for(int i=0;i<8;i++)if(o>>i&1){R[i]=L32(a);a+=4;}if(!inl)R[b]=a;}else{for(int i=0;i<8;i++)if(o>>i&1){W32(a,R[i]);a+=4;}R[b]=a;}break;}
  case 13:{u32 c=(o>>8)&15;if(c==15){swi(o&255,pc);break;}if(cond(c)){R[15]=P+((s32)(s8)o)*2;S.cyc+=2;}break;}
  case 14:R[15]=P+(((s32)((u32)o<<21))>>20);S.cyc+=2;break;
  case 15:if(!(o&0x800))R[14]=P+(((s32)((u32)o<<21))>>9);else{u32 t=R[14]+(o&0x7ff)*2;R[14]=(pc+2)|1;R[15]=t&~1u;S.cyc+=2;}break;}}
static u32 spsr(void){int b=bidx(S.cpsr);return b?S.spsr[b]:S.cpsr;}
static void arm(void){u32 pc=R[15];u32 o=rd(pc,4);R[15]=pc+4;if(!cond(o>>28))return;
#define G(i) ((i)==15?pc+8:R[i])
  if((o&0x0ffffff0)==0x012fff10){u32 v=R[o&15];if(v&1){S.cpsr|=T;R[15]=v&~1u;}else R[15]=v&~3u;S.cyc+=2;return;}
  int rn=(o>>16)&15,rd_=(o>>12)&15;
  switch((o>>25)&7){
  case 0:if((o&0x90)==0x90){int hs=(o>>5)&3;
      if(!hs){int rm=o&15,rs=(o>>8)&15;S.cyc+=3;if(o&(1<<24)){u32 a=R[rn];if(o&(1<<22)){u32 t=L8(a);W8(a,R[rm]);R[rd_]=t;}else{u32 t=L32(a);W32(a,R[rm]);R[rd_]=t;}return;}
        if(o&(1<<23)){u64 r=(o&(1<<22))?(u64)((s64)(s32)R[rm]*(s32)R[rs]):(u64)R[rm]*R[rs];if(o&(1<<21))r+=((u64)R[rn]<<32)|R[rd_];R[rd_]=(u32)r;R[rn]=r>>32;if(o&(1<<20)){nz(r>>32);if(r)S.cpsr&=~Z;}return;}
        u32 r=R[rm]*R[rs];if(o&(1<<21))r+=R[rd_];R[rn]=r;if(o&(1<<20))nz(r);return;}
      u32 of=(o&(1<<22))?((o>>4)&0xf0)|(o&15):R[o&15];if(!(o&(1<<23)))of=-of;u32 b=G(rn),a=(o&(1<<24))?b+of:b;u32 v=0;int ld=o&(1<<20);
      if(ld)v=hs==1?L16(a):hs==2?(u32)(s32)(s8)L8(a):(a&1)?(u32)(s32)(s8)L8(a):(u32)(s32)(s16)L16(a);else W16(a,rd_==15?pc+12:R[rd_]);
      if(!(o&(1<<24)))R[rn]=b+of;else if(o&(1<<21))R[rn]=a;if(ld)R[rd_]=v;return;}
  case 1:{int op=(o>>21)&15,s=!!(o&(1<<20));
    if(!s&&op>=8&&op<=11){if(!(o&(1<<21))){R[rd_]=(o&(1<<22))?spsr():S.cpsr;return;}
      u32 v=(o&(1<<25))?((o&255)>>((o>>7)&30))|(((o>>7)&30)?(o&255)<<(32-((o>>7)&30)):0):R[o&15];u32 m=0;if(o&(1<<16))m|=0xff;if(o&(1<<19))m|=0xff000000;
      if(o&(1<<22)){int b=bidx(S.cpsr);if(b)S.spsr[b]=(S.spsr[b]&~m)|(v&m);}else{if((S.cpsr&31)==16)m&=0xff000000;setcpsr((S.cpsr&~m)|(v&m&~T));}return;}
    int c=!!(S.cpsr&C),ci=c;u32 b;u32 a=G(rn);
    if(o&(1<<25)){int r=(o>>7)&30;b=o&255;if(r){b=(b>>r)|(b<<(32-r));c=b>>31;}}
    else if(o&16){u32 v=(o&15)==15?pc+12:R[o&15];if(rn==15)a=pc+12;b=sh(v,(o>>5)&3,R[(o>>8)&15]&255,0,&c);S.cyc++;}
    else b=sh(G(o&15),(o>>5)&3,(o>>7)&31,1,&c);
    int fl=s&&rd_!=15;u32 r=0;int lg=0,wb=1;if(op>=8&&op<=11)fl=1;
    switch(op){case 0:r=a&b;lg=1;break;case 1:r=a^b;lg=1;break;case 2:r=sub(a,b,fl);break;case 3:r=sub(b,a,fl);break;case 4:r=add(a,b,0,fl);break;case 5:r=add(a,b,ci,fl);break;case 6:r=add(a,~b,ci,fl);break;case 7:r=add(b,~a,ci,fl);break;
      case 8:r=a&b;lg=1;wb=0;break;case 9:r=a^b;lg=1;wb=0;break;case 10:sub(a,b,1);wb=0;break;case 11:add(a,b,0,1);wb=0;break;case 12:r=a|b;lg=1;break;case 13:r=b;lg=1;break;case 14:r=a&~b;lg=1;break;case 15:r=~b;lg=1;}
    if(lg&&fl){nz(r);fc(c);}
    if(wb){if(rd_==15){if(s)setcpsr(spsr());R[15]=(S.cpsr&T)?r&~1u:r&~3u;S.cyc+=2;}else R[rd_]=r;}return;}
  case 2:case 3:{int c=!!(S.cpsr&C);u32 of=(o&(1<<25))?sh(G(o&15),(o>>5)&3,(o>>7)&31,1,&c):o&0xfff;if(!(o&(1<<23)))of=-of;u32 b=G(rn),a=(o&(1<<24))?b+of:b;u32 v=0;int ld=o&(1<<20);
    if(ld)v=(o&(1<<22))?L8(a):L32(a);else{v=rd_==15?pc+12:R[rd_];if(o&(1<<22))W8(a,v);else W32(a,v);}
    if(!(o&(1<<24)))R[rn]=b+of;else if(o&(1<<21))R[rn]=a;if(ld){if(rd_==15)R[15]=v&~3u;else R[rd_]=v;}return;}
  case 4:{int n=0;for(int i=0;i<16;i++)n+=o>>i&1;int P_=!!(o&(1<<24)),U=!!(o&(1<<23)),B=!!(o&(1<<22)),W=!!(o&(1<<21)),ld=!!(o&(1<<20));u32 b=R[rn];u32 a=U?b+(P_?4:0):b-n*4+(P_?0:4);u32 e=U?b+n*4:b-n*4;
    u32 om=S.cpsr&31;int ub=B&&!(ld&&(o&0x8000));if(ub)setmode(31);
    if(ld){if(W&&!ub)R[rn]=e;for(int i=0;i<16;i++)if(o>>i&1){u32 v=L32(a);a+=4;if(i==15){if(B)setcpsr(spsr());R[15]=(S.cpsr&T)?v&~1u:v&~3u;}else R[i]=v;}if(ub)setmode(om);if(W&&ub)R[rn]=e;}
    else{int first=1;for(int i=0;i<16;i++)if(o>>i&1){W32(a,i==15?pc+12:(i==rn&&!first&&W)?e:R[i]);a+=4;first=0;}if(ub)setmode(om);if(W)R[rn]=e;}return;}
  case 5:if(o&(1<<24))R[14]=pc+4;R[15]=pc+8+(((s32)(o<<8))>>6);S.cyc+=2;return;
  case 7:if(o&(1<<24))swi((o>>16)&255,pc);return;}}
static void irq(void){u32 ret=R[15]+4;u32 cp=S.cpsr;setmode(18);S.spsr[2]=cp;R[14]=ret;S.cpsr=(S.cpsr&~T)|0x80;R[15]=0x18;}
static void timers(int cy){int ov=0;for(int t=0;t<4;t++){u16 c=IO16(0x102+t*4);if(!(c&0x80)){ov=0;continue;}int inc;
    if((c&4)&&t)inc=ov;else{static const int ps[4]={0,6,8,10};S.tacc[t]+=cy;inc=S.tacc[t]>>ps[c&3];S.tacc[t]-=inc<<ps[c&3];}
    ov=0;u32 v=S.tcnt[t]+inc;while(v>0xffff){v=v-0x10000+IO16(0x100+t*4);ov++;}S.tcnt[t]=v;if(ov&&(c&0x40))IO16(0x202)|=8<<t;}}
/* returns 0 at end of frame, 1 on breakpoint */
API int run(void){
  for(;;){
    int tgt=S.hb?1232:960;int st=S.cyc;
    while(S.cyc<tgt){
      if((IO16(0x202)&IO16(0x200)&0x3fff)){S.halted=0;if((IO16(0x208)&1)&&!(S.cpsr&0x80))irq();}
      if(S.halted){S.cyc+=16;if(S.cyc>tgt)S.cyc=tgt;timers(S.cyc-st);st=S.cyc;continue;}
      curpc=R[15];
      if(nbp&&!skipbp)for(int i=0;i<nbp;i++)if(bps[i]==curpc){stophit=curpc;skipbp=1;timers(S.cyc-st);return 1;}
      skipbp=0;ring[ringp++&4095]=curpc;
      S.cyc+=(curpc>>24)>=8?3:1;
      if(S.cpsr&T)thumb();else arm();
      if(S.cyc-st>=32){timers(S.cyc-st);st=S.cyc;}
    }
    timers(S.cyc-st);
    if(!S.hb){S.hb=1;if(S.line<160){render();for(int k=0;k<2;k++){S.rx[k]+=(s16)IO16(0x22+k*16);S.ry[k]+=(s16)IO16(0x26+k*16);}dma_ev(2);}if(IO16(4)&16)IO16(0x202)|=2;}
    else{S.hb=0;S.cyc-=1232;S.line++;
      if(S.line==228){S.line=0;for(int k=0;k<2;k++){S.rx[k]=((s32)(IO32(0x28+k*16)<<4))>>4;S.ry[k]=((s32)(IO32(0x2c+k*16)<<4))>>4;}}
      if(S.line==(IO16(4)>>8)&&(IO16(4)&32))IO16(0x202)|=4;
      if(S.line==160){if(IO16(4)&8)IO16(0x202)|=1;dma_ev(1);S.frame++;return 0;}}
  }}
API int stepi(void){curpc=R[15];if(S.halted)return 0;if(S.cpsr&T)thumb();else arm();return 1;}
API void init(const u8*r,int n){memset(rom,0,sizeof rom);memcpy(rom,r,n);
  static const u32 st[]={0xe92d500f,0xe3a00301,0xe28fe000,0xe510f004,0xe8bd500f,0xe25ef004};memcpy(bios+0x18,st,sizeof st);}
API void setrom(u32 a,const u8*b,int n){memcpy(rom+a,b,n);}
API void reset(int keep){u8*f=malloc(0x20000);memcpy(f,S.flash,0x20000);memset(&S,0,sizeof S);if(keep)memcpy(S.flash,f,0x20000);else memset(S.flash,0xff,0x20000);free(f);
  S.cpsr=0x1f;R[13]=0x3007f00;S.bank[2][0]=0x3007fa0;S.bank[3][0]=0x3007fe0;R[15]=0x8000000;IO16(0x88)=0x200;IO16(0)=0x80;IO16(0x20)=IO16(0x26)=IO16(0x30)=IO16(0x36)=0x100;}
API void keys(int k){S.keys=k;}
API void*state(void){return &S;} API int state_size(void){return sizeof S;}
API void*frame(void){return fb;}
API u32 reg(int i){return i<16?R[i]:S.cpsr;} API void setreg(int i,u32 v){if(i<16)R[i]=v;else setcpsr(v);}
API u32 rmem(u32 a,int n){return rd(a,n);} API void wmem(u32 a,u32 v,int n){wr(a,v,n);}
API void setbps(const u32*b,int n){nbp=n>NBP?NBP:n;memcpy(bps,b,nbp*4);skipbp=0;}
API void watch(int i,u32 lo,u32 hi,int rw){WP w={lo,hi,rw};wps[i]=w;nwp=i+1;if(!rw)nwp=0;nwl=0;}
API int wlogn(void){return nwl;} API void*wlogp(void){return wlog;} API void wclr(void){nwl=0;}
API void*ringbuf(void){return ring;} API u32 ringpos(void){return ringp;}
API u32 frameno(void){return S.frame;}
