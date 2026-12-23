"""Original character-specific designs. All geometry is generated locally."""
import math
from math import sin, cos, pi
from . import core as c

# name, garment, trim, skin/fur, hair, height, width
CAST = {
 'BOY': ('Shy Boy',(1,.58,.025),(.65,.28,.018),(.72,.38,.22),(.065,.026,.014),.94,1),
 'GIRL': ('Knitting Girl',(.38,.16,.48),(.19,.065,.25),(.71,.40,.24),(.15,.049,.021),1.00,.92),
 'SHOP': ('Elderly Shopkeeper',(.24,.36,.33),(.14,.21,.18),(.68,.42,.28),(.57,.57,.52),1.04,1.12),
 'LIGHT': ('Lighthouse Keeper',(.055,.13,.23),(.025,.05,.09),(.57,.32,.17),(.18,.12,.075),1.14,1.04),
 'DOG': ('Fluffy Dog',(.73,.52,.29),(.30,.12,.046),(.83,.60,.34),(.27,.11,.043),.72,1.05),
 'CAT': ('Plump Cat',(.51,.53,.59),(.24,.25,.31),(.56,.58,.63),(.24,.25,.31),.70,1.26),
 'FISH': ('Grumpy Fisherman',(.19,.29,.35),(.12,.18,.23),(.56,.30,.18),(.26,.18,.14),1.10,1.13),
 'BAKER': ('Cheerful Baker',(.83,.56,.31),(.40,.18,.067),(.52,.28,.15),(.10,.039,.016),1.04,1.20),
 'KID': ('Curious Kid',(.10,.51,.48),(.055,.22,.22),(.38,.20,.115),(.035,.022,.015),.83,.91),
 'OWL': ('Sleepy Owl',(.26,.16,.37),(.14,.074,.21),(.58,.32,.13),(.28,.14,.06),.68,1.19),
 'POST': ('Postman',(.22,.37,.57),(.083,.15,.27),(.67,.38,.19),(.11,.056,.022),1.08,1.02),
 'GIANT': ('Gentle Giant',(.30,.44,.23),(.14,.25,.10),(.62,.38,.23),(.23,.095,.036),1.48,1.26),
}
ANIMALS={'DOG','CAT','OWL'}

def palette(key):
    n,co,tr,sk,ha,_,_=CAST[key]
    c.yellow=c.mat(n+' • cloth',co,.48)
    c.amber=c.mat(n+' • trim',tr,.45)
    c.yellow_light=c.mat(n+' • pocket',tuple(min(1,k*1.17+.045) for k in co),.50)
    c.skin=c.mat(n+' • skin/fur',sk,.55)
    c.hair=c.mat(n+' • hair/fur markings',ha,.58)
    c.blush=c.mat(n+' • cheeks',(.67,.23,.17),.58)
    c.mouth=c.mat(n+' • mouth',(.17,.042,.028),.62)
    c.white=c.mat(n+' • ivory',(.97,.94,.85),.25)
    c.iris=c.mat(n+' • iris',(.19,.13,.065),.25)
    c.dark=c.mat(n+' • pupil',(.008,.006,.004),.22)
    c.denim=c.mat(n+' • trousers',(.065,.12,.17),.75)
    c.boot=c.mat(n+' • boots',(.19,.11,.062) if key!='BOY' else (.65,.26,.018),.35)
    c.sole=c.mat(n+' • rubber',(.03,.04,.045),.5)
    c.button=c.mat(n+' • brass',(.53,.29,.07),.34,.45)
    c.umb1=c.mat(n+' • umbrella fabric', (1,.57,.029) if key=='BOY' else (.025,.27,.31),.34)
    c.umb2=c.mat(n+' • umbrella alternate',(.83,.39,.014) if key=='BOY' else (.045,.39,.38),.38)
    c.metal=c.mat(n+' • steel',(.26,.31,.35),.3,.65)

def ell(name,loc,scale,mat,zone=None,col=None,rot=None):
    return c.ell(name,loc,scale,mat,zone,col,rot)

def strand(name,pts,r,mat,zone=None,col=None):
    return c.line(name,pts,r,mat,col or c.body,zone)

def ring(name,center,r1,r2,thick,mat,zone=None,col=None,plane='XZ'):
    x,y,z=center
    pts=[]
    for i in range(65):
        a=i*2*pi/64
        pts.append((x+r1*cos(a),y if plane=='XZ' else y+r2*sin(a),z+r2*sin(a) if plane=='XZ' else z))
    return strand(name,pts,thick,mat,zone,col)

def box(name,loc,scale,material,zone=None,col=None,bevel=.025):
    x,y,z=scale
    verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=c.mesh(name,verts,faces,material,col or c.body,zone);o.location=loc
    mod=o.modifiers.new('Rounded edges','BEVEL');mod.width=bevel;mod.segments=1 if c.LITE else 3
    return o

def eye(s,z=1.578,y=-.282,x=.105,sz=1):
    ell('Eye white',(s*x,y,z),(.070*sz,.039,.084*sz),c.white,'head')
    ell('Iris',(s*x,y-.038,z-.006),(.043*sz,.019,.052*sz),c.iris,'head')
    ell('Pupil',(s*x,y-.053,z-.006),(.024*sz,.012,.033*sz),c.dark,'head')
    ell('Eye sparkle',(s*x-.013,y-.065,z+.014),(.013,.007,.014),c.white,'head')

def brows(s,grumpy=False,sleepy=False):
    pts=[(s*(.045+t*.12),-.289+.022*t,1.68+(.045*t if grumpy else -.025*t)+.012*sin(pi*t)) for t in [i/16 for i in range(17)]]
    strand('Brow',pts,.012 if grumpy else .009,c.hair,'head')

def mouth(smile=.014,z=1.455,y=-.294):
    strand('Mouth',[(.065*t,y+.018*abs(t),z+smile*t*t) for t in [i/12 for i in range(-12,13)]],.009,c.mouth,'head')

def torso(key):
    # Different garment profiles; shoulders share the fitted metarig coordinates.
    wide=1.13 if key in {'BAKER','SHOP','GIANT'} else 1
    coat=key in {'LIGHT','FISH','POST'}
    hem=.57 if coat else .67
    c.tube('Jacket' if coat else 'Knit tunic',[(hem,0,0,.25*wide,.165), (hem+.025,0,0,.265*wide,.176),
        (.80,0,0,.255*wide,.18),(.95,0,0,.235*wide,.162),(1.09,0,0,.245,.15),
        (1.17,0,0,.238,.135),(1.22,0,0,.13,.105),(1.25,0,0,.08,.08)],
        'Z',c.yellow,'torso')
    ell('Neck',(0,0,1.28),(.082,.075,.12),c.skin,'head')
    for sid,s in [('L',1),('R',-1)]:
        c.tube('Sleeve.'+sid,[(s*x,y,1.17,a,b) for x,y,a,b in [(.17,0,.104,.104),(.24,0,.108,.104),(.34,.018,.09,.09),(.47,.035,.082,.08),(.55,.023,.076,.073),(.68,0,.062,.059),(.705,0,.06,.057)]],'X',c.yellow,'arm.'+sid)
        c.tube('Cuff.'+sid,[(s*x,0,1.17,a,a) for x,a in [(.666,.06),(.68,.072),(.7,.07),(.713,.058)]],'X',c.amber,'forearm.'+sid)
        ell('Hand.'+sid,(s*.768,0,1.17),(.087,.052,.052),c.skin,'hand.'+sid)
        ell('Thumb.'+sid,(s*.733,-.041,1.14),(.031,.025,.041),c.skin,'hand.'+sid)
        c.tube('Trousers.'+sid,[(z,s*.14,y,a,b) for z,y,a,b in [(.16,.015,.082,.078),(.30,.01,.082,.078),(.42,-.035,.09,.083),(.56,-.017,.095,.09),(.71,0,.108,.1)]],'Z',c.denim,'leg.'+sid)
        ell('Boot.'+sid,(s*.15,.014,.19),(.10,.095,.16),c.boot,'shin.'+sid)
        ell('Shoe.'+sid,(s*.15,-.075,.082),(.115,.17,.077),c.boot,'foot.'+sid)
        ell('Sole.'+sid,(s*.15,-.075,.035),(.122,.18,.033),c.sole,'foot.'+sid)
    if coat:
        strand('Coat seam',[(0,-.176,.65),(0,-.165,.87),(0,-.153,1.1)],.011,c.amber,'torso')
        for z,y in [(.72,-.177),(.88,-.174),(1.04,-.158)]:
            ell('Brass snap',(0,y-.014,z),(.022,.014,.022),c.button,'torso')
    else:
        ring('Neckline',(0,0,1.235),.10,.090,.018,c.amber,'torso',plane='XY')
        for s in [-1,1]:
            for i in range(3):
                strand('Knit ribs',[(s*.06+i*.025,-.162,.82),(s*.06+i*.025,-.157,1.04)],.004,c.amber,'torso')

def human_face(key):
    # The face is distinct from the raincoat hood model.
    elder=key in {'SHOP','LIGHT','FISH'}
    ell('Face',(0,-.087,1.56),(.269,.220,.292),c.skin,'head')
    for s in [-1,1]:
        ell('Ear',(s*.261,-.078,1.53),(.044,.044,.067),c.skin,'head')
        ell('Cheek',(s*.167,-.267,1.49),(.044,.018,.028),c.blush,'head')
        eye(s,sz=.88 if elder else 1.05)
        brows(s,key=='FISH')
    ell('Nose',(0,-.302,1.505),(.051 if elder else .043,.044,.045),c.skin,'head')
    mouth(-.015 if key=='FISH' else .024 if key in {'BAKER','GIANT','KID'} else .013)
    if key=='GIRL':
        ell('Hair silhouette',(0,.018,1.66),(.279,.226,.249),c.hair,'head')
        for s in [-1,1]:
            ell('Braided side',(s*.245,-.075,1.49),(.063,.085,.23),c.hair,'head',rot=(0,s*.14,0))
            for i in range(4):
                ell('Braid segment',(s*.255,-.105,1.41-.047*i),(.057,.053,.050),c.hair,'head')
        for i in range(5):
            ell('Side swept fringe',(-.17+i*.078,-.235,1.77+i*.013),(.077,.048,.076),c.hair,'head',rot=(0,-.48,0))
    else:
        ell('Hair cap',(0,-.015,1.75),(.248,.189,.115),c.hair,'head')
        for i in range(5):
            ell('Hair tuft',(-.17+i*.082,-.20,1.76+.013*sin(i)),(.075,.05,.075),c.hair,'head',rot=(0,-.25,0))
    if elder:
        ell('Beard',(0,-.223,1.397),(.16,.075,.11),c.hair,'head')
        for s in [-1,1]:
            ell('Moustache',(s*.055,-.320,1.465),(.075,.03,.026),c.hair,'head',rot=(0,s*.16,0))
    if key=='GIANT':
        for s in [-1,1]: ell('Sideburn',(s*.235,-.08,1.53),(.04,.06,.085),c.hair,'head')

def new_prop(name):
    import bpy
    o=bpy.data.objects.new(name,None);c.prop.objects.link(o);o.empty_display_type='PLAIN_AXES';o.empty_display_size=.1
    o['sb_held_prop']=True
    return o

def group_prop(root,prior):
    for o in list(c.prop.objects):
        if o not in prior and o!=root and o.parent is None:
            o.parent=root

def apron(flour=False):
    cloth=c.mat('Apron linen',(.80,.75,.56) if not flour else (.94,.91,.82),.73)
    box('Apron bib',(0,-.160,.96),(.143,.023,.18),cloth,'torso',c.prop,.035)
    box('Apron skirt',(0,-.178,.735),(.222,.025,.14),cloth,'torso',c.prop,.042)
    for s in [-1,1]:
        strand('Apron strap',[(s*.11,-.174,1.11),(s*.14,-.10,1.20),(s*.11,.10,1.11)],.016,cloth,'torso',c.prop)
    strand('Waist tie',[(-.25,-.035,.85),(0,-.20,.85),(.25,-.035,.85)],.018,c.amber,'torso',c.prop)
    if flour:
        for i in range(27):
            x=.17*sin(i*2.399);z=.66+.25*((i*0.618)%1)
            ell('Flour speck',(x,-.208,z),(.009+.005*(i%3),.004,.006+.004*(i%2)),c.white,'torso',c.prop)

def cap(name,material,peak=True):
    ell(name+' crown',(0,-.015,1.79),(.288,.225,.125),material,'head',c.prop)
    ell(name+' band',(0,-.025,1.75),(.292,.232,.04),c.amber,'head',c.prop)
    if peak: ell(name+' visor',(0,-.233,1.748),(.20,.115,.027),c.amber,'head',c.prop)

def accessories(key):
    import bpy
    if key=='BOY':
        o=c.build_umbrella();o['sb_held_prop']=True;return
    if key=='GIRL':
        glow=c.mat('Enchanted scarf',(.08,.68,.53),.55)
        p=glow.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(.04,.62,.40,1);p.inputs['Emission Strength'].default_value=.7
        ring('Glowing scarf collar',(0,0,1.235),.125,.105,.041,glow,'torso',c.prop,'XY')
        box('Scarf drape',(.09,-.173,1.04),(.065,.027,.162),glow,'torso',c.prop,.025)
        for j in range(5): strand('Scarf fringe',[(.045+j*.022,-.176,.89),(.045+j*.022,-.178,.84)],.006,glow,'torso',c.prop)
    elif key=='SHOP':
        apron()
        for s in [-1,1]: ring('Round spectacles',(s*.105,-.333,1.574),.088,.09,.009,c.button,'head',c.prop)
        strand('Spectacle bridge',[(-.022,-.34,1.58),(0,-.35,1.60),(.022,-.34,1.58)],.009,c.button,'head',c.prop)
    elif key=='LIGHT':
        cap('Keeper cap',c.yellow)
        prior=set(c.prop.objects);root=new_prop('Lantern | carry root')
        brass=c.mat('Lantern bronze',(.38,.21,.053),.31,.65)
        glass=c.mat('Lantern warm glow',(1,.68,.18),.3);p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(1,.45,.07,1);p.inputs['Emission Strength'].default_value=1.7
        ell('Lantern light',(1.08,0,.79),(.10,.10,.16),glass,col=c.prop)
        for z in [.63,.96]: ell('Lantern cap',(1.08,0,z),(.14,.14,.04),brass,col=c.prop)
        for i in range(6):
            a=i*pi/3;x=1.08+.115*cos(a);y=.115*sin(a)
            strand('Lantern frame',[(x,y,.66),(x,y,.93)],.012,brass,col=c.prop)
        ring('Lantern handle',(1.08,0,1.0),.10,.10,.013,brass,col=c.prop);group_prop(root,prior)
    elif key=='FISH':
        cap('Fisherman knit cap',c.yellow,False)
        prior=set(c.prop.objects);root=new_prop('Bucket | carry root')
        # Open bucket: separate outer and inner rows, joined at rim and bottom.
        m=c.mat('Weathered bucket',(.31,.41,.43),.45,.45)
        c.tube('Bucket',[(.48,1.10,0,.12,.12),(.50,1.10,0,.13,.13),(.75,1.10,0,.17,.17),(.77,1.10,0,.17,.17),(.77,1.10,0,.15,.15),(.53,1.10,0,.108,.108)],'Z',m,None,c.prop,sub=0)
        ring('Bucket handle',(1.10,0,.75),.17,.17,.010,c.metal,col=c.prop)
        group_prop(root,prior)
    elif key=='BAKER':
        apron(True)
        ell('Baker toque band',(0,0,1.82),(.25,.19,.075),c.white,'head',c.prop)
        for a in range(6):
            t=a*pi/3;ell('Toque puff',(.125*cos(t),.095*sin(t),1.91),(.137,.12,.12),c.white,'head',c.prop)
    elif key=='KID':
        prior=set(c.prop.objects);root=new_prop('Magnifying glass | carry root')
        ring('Magnifying rim',(1.08,0,1.09),.145,.145,.018,c.button,col=c.prop)
        strand('Magnifier grip',[(1.08,0,.94),(1.08,0,.70)],.035,c.hair,col=c.prop)
        lens=c.mat('Magnifier blue glass',(.18,.55,.68),.14)
        p=lens.node_tree.nodes.get('Principled BSDF');p.inputs['Transmission Weight'].default_value=.75
        ell('Magnifier lens',(1.08,0,1.09),(.13,.012,.13),lens,col=c.prop)
        group_prop(root,prior)
    elif key=='POST':
        cap('Postal cap',c.yellow)
        prior=set(c.prop.objects);root=new_prop('Letter satchel | carry root')
        leather=c.mat('Satchel leather',(.29,.105,.035),.55)
        box('Satchel body',(1.10,0,.77),(.21,.09,.16),leather,col=c.prop,bevel=.04)
        box('Satchel flap',(1.10,-.08,.84),(.21,.035,.085),c.amber,col=c.prop,bevel=.02)
        ring('Satchel strap',(1.10,0,.94),.18,.20,.018,leather,col=c.prop)
        for i in range(3):
            box('Envelope',(1.02+i*.075,-.005,.94+i*.025),(.056,.016,.075),c.white,col=c.prop,bevel=.004)
            strand('Envelope fold',[(.97+i*.075,-.024,.96+i*.025),(1.02+i*.075,-.024,.925+i*.025),(1.07+i*.075,-.024,.96+i*.025)],.003,c.amber,col=c.prop)
        group_prop(root,prior)
    elif key=='GIANT':
        leaf=c.mat('Crown leaves',(.08,.35,.13),.74);petal=c.mat('Crown petals',(.92,.36,.32),.55)
        ring('Flower crown',(0,-.01,1.80),.258,.225,.018,leaf,'head',c.prop,'XY')
        for i in range(10):
            t=i*pi/5; x=.258*cos(t);y=-.01+.225*sin(t)
            ell('Leaf',(x,y,1.81),(.05,.028,.022),leaf,'head',c.prop,rot=(0,0,t))
            for j in range(5):
                a=j*2*pi/5;ell('Flower petal',(x+.022*cos(a),y+.022*sin(a),1.84),(.022,.023,.012),petal,'head',c.prop)
            ell('Flower center',(x,y,1.85),(.014,.014,.011),c.button,'head',c.prop)

def animal(key):
    fur=c.skin; marking=c.hair
    belly=c.mat('Cream chest',(.83,.70,.48) if key!='CAT' else (.83,.83,.79),.68)
    ell('Body',(0,.01,.89),(.31,.21,.35),fur if key!='OWL' else c.yellow,'torso')
    ell('Chest',(0,-.16,.92),(.23,.08,.25),belly if key!='OWL' else c.yellow_light,'torso')
    ell('Face',(0,-.075,1.53),(.32,.235,.30),fur,'head')
    for sid,s in [('L',1),('R',-1)]:
        if key=='OWL':
            ell('Wing upper.'+sid,(s*.37,.02,1.17),(.24,.094,.12),marking,'upper_arm.'+sid)
            ell('Wing outer.'+sid,(s*.59,.025,1.17),(.20,.081,.11),fur,'forearm.'+sid)
            for j in range(4): ell('Flight feather.'+sid,(s*(.68+j*.027),.015,1.13-j*.025),(.13,.034,.043),marking,'hand.'+sid,rot=(0,s*.35,0))
        else:
            c.tube('Furry arm.'+sid,[(s*x,y,1.17,a,b) for x,y,a,b in [(.2,0,.125,.12),(.33,.018,.105,.1),(.47,.035,.085,.087),(.58,.02,.08,.078),(.70,0,.078,.076)]],'X',fur,'arm.'+sid)
            ell('Paw.'+sid,(s*.765,-.005,1.17),(.1,.065,.078),belly,'hand.'+sid)
            for i in range(3): ell('Paw toe.'+sid,(s*.825,-.045+i*.04,1.17),(.045,.024,.035),belly,'hand.'+sid)
        ell('Thigh.'+sid,(s*.14,-.005,.49),(.135,.13,.22),fur,'thigh.'+sid)
        ell('Shin.'+sid,(s*.15,.008,.26),(.105,.095,.15),fur,'shin.'+sid)
        ell('Foot.'+sid,(s*.15,-.075,.083),(.13,.15,.08),c.button if key=='OWL' else belly,'foot.'+sid)
        if key=='DOG':
            ell('Floppy ear',(s*.285,.012,1.47),(.11,.105,.21),marking,'head',rot=(0,s*.2,0))
            ell('Muzzle',(s*.074,-.272,1.45),(.105,.078,.09),belly,'head')
            for j in range(4): ell('Fluff',(s*(.245+j*.01),-.07,1.34+j*.055),(.085,.065,.07),fur,'head')
        elif key=='CAT':
            ell('Pointed ear',(s*.228,-.035,1.78),(.10,.075,.15),fur,'head',rot=(0,s*.37,0))
            ell('Inner ear',(s*.232,-.095,1.79),(.06,.025,.09),c.blush,'head',rot=(0,s*.37,0))
            ell('Muzzle',(s*.066,-.285,1.45),(.092,.073,.064),belly,'head')
            for j in range(3): strand('Whisker',[(s*.12,-.324,1.46),(s*.225,-.33,1.47+j*.025),(s*.33,-.30,1.45+j*.043)],.0035,c.white,'head')
        else:
            ell('Facial disk',(s*.116,-.237,1.57),(.16,.08,.17),belly,'head')
            ell('Ear tuft',(s*.225,.002,1.77),(.059,.065,.102),marking,'head',rot=(0,s*.3,0))
        eye(s,1.59,-.302,.115,1.0 if key!='OWL' else .90)
        if key=='OWL':
            strand('Sleepy brow',[(s*.047,-.347,1.645),(s*.115,-.35,1.63),(s*.18,-.336,1.64)],.019,marking,'head')
    if key=='OWL':
        ell('Beak',(0,-.324,1.483),(.058,.072,.060),c.button,'head')
        for s in [-1,1]:
            for j in range(3): strand('Sweater knit',[(s*(.065+j*.056),-.236,.78),(s*(.065+j*.056),-.244,.96)],.007,c.amber,'torso',c.prop)
        ring('Sweater collar',(0,0,1.20),.22,.16,.032,c.amber,'torso',c.prop,'XY')
        ring('Sweater hem',(0,0,.68),.25,.17,.022,c.amber,'torso',c.prop,'XY')
    else:
        ell('Nose',(0,-.351,1.48),(.06,.04,.043),c.dark,'head')
        mouth(.019,1.42,-.335)
        # Two individually weighted tail pieces in custom FK skeleton.
        tail_y=.40 if key=='DOG' else .49
        ell('Tail base',(0,.32,.83),(.085,.16,.085),fur,'tail.001',rot=(.36,0,0))
        ell('Tail tip',(0,tail_y,.99),(.07,.11,.16),marking if key=='DOG' else fur,'tail.002',rot=(.52,0,0))
        if key=='DOG':
            red=c.mat('Red collar',(.75,.035,.028),.45)
            ring('Red collar',(0,0,1.24),.205,.15,.028,red,'torso',c.prop,'XY')
            ell('Collar tag',(0,-.186,1.20),(.043,.014,.047),c.button,'torso',c.prop)
        else:
            hat=c.mat('Tiny plum hat',(.24,.09,.21),.47)
            ell('Tiny hat brim',(.13,-.02,1.795),(.16,.13,.029),hat,'head',c.prop,rot=(0,.23,0))
            ell('Tiny hat crown',(.13,-.02,1.87),(.105,.09,.084),hat,'head',c.prop,rot=(0,.23,0))

def build(key):
    palette(key)
    if key=='BOY': c.build_model()
    elif key in ANIMALS: animal(key);from . import art;art.refine(key);return
    else: torso(key);human_face(key)
    accessories(key)
    from . import art
    art.refine(key)
