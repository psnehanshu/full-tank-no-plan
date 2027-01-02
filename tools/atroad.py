"""AT Road from Jalukbari to Paltan Bazar, written down stretch by stretch like nh27.py does for the highway.  Stations are 50 m apart and
start at 1000, so that nothing meant for the highway applies here; places are given as (photo of the survey, metres further on).
Observed from street-level photos; only measurements and descriptions are kept here, no imagery.
L is the carriageway driven towards Paltan Bazar (north side), R the one driven back.  world.py uses this module when ROAD=at."""
import json,os,math,numpy as np
from nh27 import ADS,ad,WATERZ,LAKEZ
_J=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'corridor_at.json')));PH=_J['photo'];_M=np.array(_J['mid'])-_J['O']
def p(k,m=0.):return PH[k]+m/50                       # station of a photo
def x_(x,y=None):                                     # station nearest to a place on the local map
    d=np.abs(_M[:,0]-x) if y is None else np.hypot(_M[:,0]-x,_M[:,1]-y);return 1000+int(d.argmin())*4/50
END=1000+(len(_M)-1)*4/50
# ---------- heights above 52 m: the road in the valley, over the saddle at Kamakhya, along the river, through the town
LEVEL=[(1000,2.11),(1000.6,2.1),(1003,1.6),(1007,.7),(1010,.35),(1014,.4),(1017,1.2),(1020,1.),(1023,.9),(1026,1.5),(1030,1.7),(1034,3.),(1037,4.6),(1040,5.9),(1044,7.2),(1048,8.2),(1052,8.9),(1058,9.6),(1064,10.4),(1070,11.6),(1073,11.7),(1076,10.6),(1080,8.9),(1084,7.9),(1089,7.),(1092,6.),(1095,5.3),(1100,4.9),(1104,4.5),(1108,4.6),(1113,5.2),(1118,5.2),(1124,5.6),(1131,5.8),(1136,6.9),(1141,7.6),(1146,6.9),(1152,6.3),(1158,6.),(1163,6.1),(1167,5.2),(1178,4.9)]
_f0,_f1=p('04/1',-52),p('06/1',-12)                   # the long flyover from Maligaon to the Kamakhya gate
LIFT_L=LIFT_R=[(1000,0),(1024.9,0),(1026.6,2.6),(1028.2,6.),(1029,7.1),(1030,7.2),(1031,6.3),(1032.6,3.4),(1034.,.5),(1034.4,0),(_f0,0),(_f0+.5,1.2),(_f0+1.7,4.9),(_f0+2.6,6.3),(_f0+4,6.8),(1076.2,6.8),(1077.6,5.7),(1079.2,3.3),(1080.6,1.3),(_f1,0),
 (1128.6,0),(1130.4,2.9),(1132.2,6.),(1133.3,7.1),(1135.2,7.1),(1136.6,5.8),(1138.6,2.8),(1140.3,.3),(1140.6,0),(1200,0)]
DECK_L=DECK_R=GROUND=[(-90,0),(0,0)];BANK_L=BANK_R=[];SPAN_L=SPAN_R=(-9e3,-9e3);OPEN_R=[];WALLED=[];MOUTH={1:[],-1:[]}
ROB=(1028.96,1029.88);TR2=(1133.94,1134.90)           # the two steel trusses over the railway
SP1=(_f0+1.75,1077.45);SP2=(1131.5,1137.7)            # the stretches on piers
OPENINGS=[(1027.9,1031.4),SP1,SP2];OWN=[SP1,SP2,(1026.,1034.)]   # OWN: girders and piers come from at_scene.py
# ---------- widths
MEDIAN=[(1000,1.1),(1008,1.35),(1024.6,1.2),(1026,1.05),(1027.6,1.2),(1028.4,1.75),(1032.8,1.75),(1034.3,.8),(1035.6,.42),(1081.4,.42),(1083.4,1.5),(1102.4,1.5),(1104.4,.6),(1105.4,.01),(1110.5,.01),(1111.3,5.3),(1116.,5.3),(1116.5,2.1),(1117.3,2.1),(1117.9,.01),(1200,.01)]
WIDTH_L=WIDTH_R=[(1000,8.7),(1024.8,8.6),(1026.2,7.6),(1081.6,7.5),(1083,7.8),(1103,7.8),(1105,7.2),(1110.6,7.),(1112,6.6),(1116.6,6.6),(1117.4,6.4),(1118.6,5.15),(1128.,5.15),(1129,3.9),(1140.3,3.9),(1141.6,5.6),(1161,5.7),(1164,5.7),(1167.4,6.8),(1200,7.)]
_sh=[(1000,0),(1000.5,1.6),(1001.5,2.3),(1024.4,2.3),(1025.2,.35),(1081.8,.35),(1083,.9),(1110.6,1.1),(1111.4,.3),(1117.3,.3),(1118.4,1.35),(1128.2,1.3),(1128.8,.3),(1140.4,.3),(1141.4,1.35),(1200,1.35)]
SHOULDER_L=SHOULDER_R=_sh
SERVICE_L=SERVICE_R=[(_f0-.75,_f1+1.1)];_so=[(_f0-.8,12.4),(_f0+1.,12.6),(_f0+2.1,10.7),(1076.9,10.7),(1078.1,12.6),(_f1+1.2,12.4)];SERVICE_AT=[(1,_so),(-1,_so)]
SIDE_=[(1117.55,1128.75),(1140.45,1200)]              # no lane markings: the narrow streets of the old town
# ---------- what the road looks like
LEFT=[(1000.35,1024.5,'dirt'),(1025.,1034.3,'own'),(_f0+.05,_f1,'own'),(1083.2,1110.9,'kerb walk'),(1111.1,1116.3,'kerb walk'),(1116.3,1117.4,'own'),(1118.1,1128.5,'kerb walk'),(1128.75,1140.5,'own'),(1140.8,1160.9,'kerb walk'),(1163.,1177,'kerb walk')]
RIGHT=[(1000.35,1024.5,'dirt'),(1025.,1034.3,'own'),(_f0+.05,_f1,'own'),(1083.2,1110.9,'kerb walk'),(1111.1,1116.3,'kerb walk'),(1116.3,1117.4,'own'),(1118.1,1128.5,'kerb walk'),(1128.75,1140.5,'own'),(1140.8,1160.9,'kerb walk'),(1163.,1177,'kerb walk')]
MID=[(1000.1,1024.7,'planted'),(1025.2,1034.1,'open'),(1083.,1103.6,'planted'),(1111.,1117.5,'open'),(1105.,1110.9,'flush'),(1117.6,1200,'flush')]
INNER_L=INNER_R=[(1025.,1034.2,'own'),(1111.,1117.5,'kerb')]
WATER=[(p('03/11',-12),p('03/11',20))];WATER_R=[];GUARDS=[];GUARDS_R=[];FOREST=[];WOODS=[];LUSH=[(1036,1104)];FIELDS=[]
GANTRY=[];SIGNS=[];BILL=[(1001.02,'M',0,6.6,4.2,7.4,'momo/hero'),(1003.5,'M',0,5.4,3.6,7.4,'legend'),(1006.3,'R',17.,9.,5.8,7.4,'chilli/silk','pole'),(1009.5,'M',0,6.6,4.2,7.4,'tea/boat'),(1012.6,'M',0,6.,4.,7.4,'legend'),(1015.75,'M',0,8.4,5.2,7.4,'rhino/net'),(1018.3,'M',0,4.4,5.6,6.6,'astro/pitha'),(1021.3,'M',0,6.,4.,7.4,'bihu/legend'),(1024.3,'M',0,6.,3.8,7.4,'khorisa/tyre'),
 (1028.,'R',19.,10.,6.3,10.,'legend','pole'),(1031.7,'L',19.,9.,5.8,9.5,'mosquito/eyes','pole'),(1084.3,'M',0,8.4,5.2,7.2,'cruise/matri'),(1089.6,'M',0,6.,4.,7.2,'legend'),(1094.7,'M',0,6.,3.8,7.2,'paan/amb'),(1099.3,'M',0,6.6,4.2,7.2,'school/hero'),(1102.9,'M',0,6.,4.,7.2,'legend'),(1104.15,'L',13.5,8.4,5.2,7.,'silk/momo','pole'),(1116.2,'L',14.,8.4,5.2,7.,'boat/legend','pole'),
 (1134.,'R',18.,11.,7.,12.,'legend'),(1135.6,'L',19.,9.,5.8,12.,'pitha/rhino'),(1146.6,'L',13.5,8.4,5.4,7.4,'net/chilli','pole'),(1148.7,'L',13.5,8.4,5.6,7.4,'legend','pole'),(1152.6,'L',13.5,8.4,5.2,7.4,'tea/bihu','pole'),(1156.3,'L',13.5,7.2,4.8,7.4,'eyes/khorisa','pole'),(1161.9,'R',13.5,8.4,5.4,8.4,'legend','pole')];RED=[];BARS=[];HATCH=[];GORE=[];SHEDWALL=[];HEAPS=[];BAMBOO=[]
OWN_UNDER=True
WIDE=[(1034.5,1043),(1109,1119)]                     # one can drive further away from the road here: see the arms in at_scene.py
NOLAMP=[(1104.4,1111.),(1117.6,1128.4),(1140.9,1180.)]   # no divider there
