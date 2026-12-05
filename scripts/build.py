"""手順2: 駅データ.jp の CSV から九州7県の駅・路線・接続を抽出し、geo.json の線形を付けて build/data.json に出力する"""
import re,json,collections
from common import act,ln,co,edges,area,gkey
lines=sorted(edges)
# ラインカラー。駅データ.jp に色があるのは東京メトロだけなので、他は公式の色に近い値を手で入れている（要確認）
# 2026-12-03: 一部の色を日本語版 Wikipedia「日本の鉄道ラインカラー一覧」の記載値に直した（路線自身の色と判断できたものだけ）
# ラインカラー（2026-12-05）。日本語版 Wikipedia「日本の鉄道ラインカラー一覧」に色名があるもの（福岡市地下鉄・長崎/熊本/鹿児島の市電の系統色・
# 肥薩おれんじ鉄道・博多南線・山陽新幹線）はその色名に近い値。JR九州（2018年からの北部九州の路線記号の色）は表の色が画像だけで読めず、
# その他の路線とあわせて仮の色を手で入れた（要確認）
COL={
'11612':'#1F5FAF','11901':'#1D2B5C',
'11902':'#E60012','11903':'#E60012','11904':'#E60012','11905':'#F39800','11906':'#0072BC','11907':'#0072BC',
'11908':'#7B3F98','11909':'#00A0C6','11910':'#8F5A2B','11911':'#7B3F98','11912':'#6D8B2F','11913':'#2E9B55','11914':'#E85298',
'11915':'#9C7A3C','11916':'#00A497','11917':'#00A497','11918':'#D9A800','11920':'#00A0C6','11921':'#B5462F','11922':'#4FA6D8',
'11923':'#C9252F','11924':'#3E7CB1','11925':'#6F8F3A','11926':'#6F8F3A','11927':'#00B0D8','11928':'#E4007F','11929':'#2BA36B','11930':'#F08300',
'36001':'#D7000F','36002':'#D7000F','36003':'#D7000F','36004':'#0072BC',
'99901':'#2E8B57','99902':'#00A0E9','99903':'#00A0E9','99904':'#00A0E9','99905':'#F37321','99906':'#1E6FBA','99907':'#00A650',
'99908':'#E8B000','99909':'#E95295','99910':'#C47A2C','99911':'#C47A2C','99912':'#C9252F',
'99913':'#1E6FBA','99914':'#E60012','99915':'#E8B000','99916':'#00A650','99917':'#E05A1E','99918':'#E05A1E','99919':'#2BA36B','99920':'#8A5CB8',
'99921':'#F08300','99922':'#E60012','99923':'#1E6FBA','99925':'#1E6FBA','99926':'#E60012','99928':'#2E5FA8'}
# 路線名の「(東京～熱海)」のような区間の注記は外す。外すと他の路線と同じ名前になる場合（八高線など）は残す
_short=lambda l:re.sub(r'\([^)]*～[^)]*\)','',ln[l]['line_name'])
_cnt=collections.Counter(_short(l) for l in edges)
def lname(l):
  n=_short(l)
  return n if _cnt[n]==1 else ln[l]['line_name']
used=set()
for l in lines:
  for a,b in edges[l]: used.add(a);used.add(b)
# 乗換駅のまとめ方: 駅データ.jp のグループコードが同じでも、駅名が違えば別の駅として扱う（common.gkey）
# （例: 御茶ノ水と新御茶ノ水、京成関屋と牛田）。〈〉内の副名と「ヶ/ケ」の表記ゆれは同じ名前とみなす
gm=collections.defaultdict(list)
for c in used: gm[gkey(c)].append(c)
gkeys=sorted(gm,key=lambda k:(int(k.split('|')[0]),min(int(c) for c in gm[k])))
gidx={g:i for i,g in enumerate(gkeys)}
# 駅の位置は、線路上の位置（geom.py の build/anchor.json）があればそれを使う。なければ駅データ.jp の座標
ANC=json.load(open('build/anchor.json',encoding='utf-8'))
pos=lambda c:ANC.get(c) or [float(act[c]['lat']),float(act[c]['lon'])]
G=[]
for g in gkeys:
  mem=sorted(gm[g]);nm=collections.Counter(act[c]['station_name'] for c in mem)
  s0=act[min(mem,key=lambda c:(-nm[act[c]['station_name']],len(act[c]['station_name']),int(c)))]  # 最も多い表記、同数なら短い表記
  ws=[area(act[c]) for c in mem];w=next((x for x in ws if x),'')
  G.append({'n':s0['station_name'],'w':w,'la':round(sum(pos(c)[0] for c in mem)/len(mem),5),'lo':round(sum(pos(c)[1] for c in mem)/len(mem),5),'l':[],'o':0 if w else 1})
L=[]
GEO=json.load(open('build/geo.json',encoding='utf-8'))
for li,l in enumerate(lines):
  cs=sorted({c for e in edges[l] for c in e},key=lambda c:(int(act[c]['e_sort'] or c),int(c)))
  ix={c:i for i,c in enumerate(cs)}
  L.append({'n':lname(l),'c':('#'+ln[l]['line_color_c']) if ln[l]['line_color_c'] else COL.get(l,'#888888'),'co':co[ln[l]['company_cd']]['company_name'],
    's':[[gidx[gkey(c)],round(pos(c)[0],5),round(pos(c)[1],5)] for c in cs],'e':[[ix[a],ix[b]] for a,b in edges[l]],'g':[[v for p in GEO[f'{l}|{a}|{b}'] for v in p] if f'{l}|{a}|{b}' in GEO else 0 for a,b in edges[l]]})
  for c in cs:
    gl=G[gidx[gkey(c)]]['l']
    if li not in gl: gl.append(li)
d={'L':L,'G':G}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('build/data.json','w',encoding='utf-8').write(s)
print(len(G),sum(1-g['o'] for g in G),len(s))
