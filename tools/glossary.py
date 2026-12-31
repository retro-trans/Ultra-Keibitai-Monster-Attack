"""glossary.py : writes work/glossary/*.json. People, groups and terms are kept here by hand; unit, weapon and
place names are read from the string table so the glossary always equals the shipped text."""
import json,os
from strip_jp import load,EN,ROOT
S=[r['id'] for r in load('strings')]; J={r['id']:r['jp'] for r in load('strings')}
T={r['id']:r['en'] for r in json.load(open(EN+'strings.en.json',encoding='utf8'))}
W='https://ultra.fandom.com/wiki/'; TV='https://www.tvtropes.org/pmwiki/pmwiki.php/Characters/'
SSSP,UG,MAT=TV+'UltraSeriesSSSP',TV+'UltraSeriesUltraGarrison',W+'MAT_(Monster_Attack_Team)'
UNCONF={'Magma Riser','MAT Gyro','Pellucidar','Mars 133','Yametaranse','Barricane','Seamons','Iyros','Dimode','Lighton'}
def rng(a,b):
    o=[]
    for i in S:
        if a<=i<=b:
            e=T[i]; o.append(dict(jp=J[i],en=e,row=i,note='spelling not confirmed on the wiki' if any(u in e for u in UNCONF) else ''))
    return o
def person(jp,en,team,role,call,voice,src): return dict(jp=jp,en=en,team=team,role=role,called=call,voice=voice,source=src)
people=[
 person('ムラマツ','Muramatsu','Science Patrol','captain, 36','"Cap"','calm, exact orders','game profile; '+SSSP),
 person('ハヤタ','Hayata','Science Patrol','deputy, 25; becomes Ultraman','Hayata','steady, polite, brave','game profile; '+SSSP),
 person('アラシ','Arashi','Science Patrol','marksman, 26; carries the Spider Shot','Arashi','blunt, quick to swear','game profile; '+SSSP),
 person('イデ','Ide','Science Patrol','inventor, 24','Ide','silly, excitable','game profile; '+SSSP),
 person('フジ','Fuji','Science Patrol','communications, 21; she (the only woman in the team)','Fuji','polite, firm','game profile; '+SSSP),
 person('キリヤマ','Kiriyama','Ultra Guard','captain, 38','"Captain"','strict, short commands','game profile; '+UG),
 person('ダン','Dan (Moroboshi)','Ultra Guard','member, 23; is Ultraseven','Dan','earnest, keeps his secret','game profile; '+UG),
 person('フルハシ','Furuhashi','Ultra Guard','strongest arm in the TDF, 29','Furuhashi','rough, loud','game profile; '+UG),
 person('ソガ','Soga','Ultra Guard','marksman','Soga','hot-blooded','game profile; '+W+'Soga'),
 person('アマギ','Amagi','Ultra Guard','data analyst; dislikes combat','Amagi','careful, technical','game profile; '+UG),
 person('アンヌ','Anne','Ultra Guard','member, 20; she (the only woman in the team)','Anne','warm, stubborn','game profile; '+UG),
 person('クラタ','Kurata','Ultra Guard','captain of Space Station V3, old friend of Kiriyama','Kurata','cocky veteran','game profile'),
 person('加藤／カトウ','Kato','MAT','first captain of MAT','"Captain"','trusted, measured','game profile; '+MAT),
 person('伊吹／イブキ','Ibuki','MAT','second captain of MAT','"Captain"','strict but understanding','game profile; '+MAT),
 person('郷／ゴウ','Go (Hideki Go)','MAT','member; merged with Ultraman Jack','Go','driven, headstrong','game profile; https://en.wikipedia.org/wiki/List_of_Return_of_Ultraman_characters'),
 person('南／ミナミ','Minami','MAT','holds the team together','Minami','friendly','game profile; '+MAT),
 person('岸田／キシダ','Kishida','MAT','expert marksman, knows monster data','Kishida','sharp, proud','game profile; '+MAT),
 person('上野／ウエノ','Ueno','MAT','life and soul of the team','Ueno','eager','game profile; '+MAT),
 person('丘／オカ','Oka','MAT','pilot and martial artist; she (the only woman in the team)','Oka','polite, brisk','game profile; '+MAT),
 person('次郎','Jiro (Sakata)','civilian','boy close to Go','Jiro','child','https://en.wikipedia.org/wiki/List_of_Return_of_Ultraman_characters'),
 person('アキ','Aki (Sakata)','civilian','sister of Jiro','Aki','','https://en.wikipedia.org/wiki/List_of_Return_of_Ultraman_characters')]
orgs=[dict(jp=a,en=b,note=c) for a,b,c in (
 ('科学特捜隊／科特隊','Science Patrol','"Sci. Patrol" only in narrow type labels'),('国際科学警察機構','International Science Police',''),
 ('ウルトラ警備隊','Ultra Guard',''),('ＭＡＴ','MAT (Monster Attack Team)',''),('地球防衛軍','Terrestrial Defense Force / TDF',W+'TDF_(Terrestrial_Defense_Force)'),
 ('自衛隊／自衛官','JSDF / JSDF Soldier','speaker name: JSDF'),('宇宙警備隊','Space Garrison','Zoffy is its captain'))]
terms=[dict(jp=a,en=b,note=c) for a,b,c in (
 ('了解','Roger!',''),('キャップ','Cap','only for Muramatsu'),('隊長','Captain',''),('隊員','Crew / member',''),('ウルトラ５つの誓い','The Five Ultra Oaths',''),
 ('アンドロイド０指令','Android Zero Directive',''),('宇宙ステーションＶ３','Space Station V3',''),('多々良島','Tatara Island',''),('ジョンスン島','Johnson Island',''),
 ('反撃不能','Can\'t counter',''),('味方フェイズ','Allied Phase',''),('敵フェイズ','Enemy Phase',''),('図鑑','Database',''),('味方戦力','Our Forces',''),('支持率','Support',''),
 ('改造／開発','Upgrade',''),('能力','Status',''),('作戦室','War Room',''),('出動準備','Launch',''),('作戦終了','MISSION END',''),('星人','Alien + name','plural for the people: Baltans, Pedans'))]
def main():
    out=dict(people=people,organizations=orgs,terms=terms,units=rng('0579B0','05801C'),weapons=rng('05802C','0584B8'),
             terrain=rng('058F34','05917C'),stage_titles=rng('059C30','059E48'))
    os.makedirs(ROOT+'/work/glossary',exist_ok=True)
    for k,v in out.items():
        json.dump(v,open(ROOT+'/work/glossary/%s.json'%k,'w',encoding='utf8',newline='\n'),ensure_ascii=False,indent=1); print(k,len(v))
if __name__=='__main__': main()
