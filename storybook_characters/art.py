"""Art-direction pass: sculpted forms and procedural material detail, no external assets."""
import math
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector
from . import core as c

def remove_prefix(prefixes,zone=None):
    import bpy
    for o,z in list(c.skin_parts):
        if (zone is None or z==zone) and o.name.startswith(prefixes):
            c.skin_parts.remove((o,z));bpy.data.objects.remove(o,do_unlink=True)

def surface(material,scale,strength=.12,distance=.005,variation=.09):
    """Microtexture using generated coordinates; works in Cycles/Eevee."""
    if c.LITE:return
    nt=material.node_tree; p=nt.nodes.get('Principled BSDF')
    t=nt.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale
    t.inputs['Detail'].default_value=3.0;t.inputs['Roughness'].default_value=.65
    ramp=nt.nodes.new('ShaderNodeValToRGB');rgb=tuple(p.inputs['Base Color'].default_value[:3])
    for e,f in zip(ramp.color_ramp.elements,(1-variation,1+variation)):
        e.color=(*[min(1,x*f) for x in rgb],1)
    nt.links.new(t.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],p.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=distance
    nt.links.new(t.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],p.inputs['Normal'])

def spline(points,steps=8):
    """Catmull Rom interpolation through control points."""
    p=[Vector(k) for k in points];out=[]
    for i in range(len(p)-1):
        a,b,d,e=p[max(0,i-1)],p[i],p[i+1],p[min(len(p)-1,i+2)]
        for j in range(steps):
            t=j/steps
            out.append(.5*((2*b)+(-a+d)*t+(2*a-5*b+4*d-e)*t*t+(-a+3*b-3*d+e)*t*t*t))
    return out+[p[-1]]

def sweep(name,points,width,depth,mat,zone='head',col=None,detail=12,taper=True):
    pts=spline(points,steps=4 if c.LITE else 8);detail=min(detail,8) if c.LITE else detail;vs=[];fs=[]
    for j,p in enumerate(pts):
        t=j/(len(pts)-1);axis=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        normal=Vector((0,-1,0))
        if abs(axis.dot(normal))>.97:normal=Vector((0,0,1))
        side=axis.cross(normal).normalized();normal=side.cross(axis).normalized()
        f=(.30+.70*sin(pi*t)**.55)*(1-.94*t**5) if taper else 1
        for i in range(detail):
            a=2*pi*i/detail;vs.append(p+f*(side*width*cos(a)+normal*depth*sin(a)))
    for j in range(len(pts)-1):
        for i in range(detail):
            a=j*detail+i;b=j*detail+(i+1)%detail;fs.append((a,b,b+detail,a+detail))
    fs.extend([tuple(reversed(range(detail))),tuple(range((len(pts)-1)*detail,len(pts)*detail))])
    return c.mesh(name,vs,[tuple(reversed(f)) for f in fs],mat,col or c.body,zone)

def roundbox(name,loc,scale,mat,zone,col=None,bevel=.025):
    x,y,z=scale
    vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=c.mesh(name,vs,f,mat,col or c.body,zone);o.location=loc
    mod=o.modifiers.new('Soft sculpted edges','BEVEL');mod.width=bevel;mod.segments=2 if c.LITE else 4
    mod=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL');return o

def g(x,z,cx,cz,sx,sz):return exp(-((x-cx)/sx)**2-((z-cz)/sz)**2)
def face_shape(key):
    # Smooth cranium, tapering chin and integrated cheek, nose and socket relief.
    elder=key in {'SHOP','LIGHT','FISH'}
    rx=.276*{'GIANT':1.055,'BAKER':1.06,'SHOP':1.025,'GIRL':.97,'KID':.97,'LIGHT':.97,'FISH':1.025}.get(key,1);rz=.284;cy=-.075;cz=1.565
    def rad(z):return sqrt(max(0,1-((z-cz)/rz)**2))
    def taper(z):return .90+.10*max(0,min(1,(z-1.30)/.22))
    def relief(x,z):
        r=.019*g(x,z,0,1.55,.032,.09)+.042*g(x,z,0,1.505,.046,.037)
        r+=.013*(g(x,z,-.147,1.49,.078,.076)+g(x,z,.147,1.49,.078,.076))
        r-=.010*(g(x,z,-.104,1.58,.057,.065)+g(x,z,.104,1.58,.057,.065))
        r+=.012*g(x,z,0,1.448,.091,.049)
        return r
    def front(x,z):
        rr=rad(z);m=max(.001,rx*taper(z)*rr)
        return cy-.225*rr*sqrt(max(.001,1-(x/m)**2))-relief(x,z)
    u,v=(40,30) if c.LITE else (72,56);vs=[(0,cy,cz+rz)];fs=[]
    for j in range(1,v):
        a=pi*j/v;z=cz+rz*cos(a);rr=sin(a)
        for i in range(u):
            t=i*2*pi/u;x=rx*taper(z)*rr*cos(t);y=cy+.225*rr*sin(t)
            if sin(t)<0:y-=relief(x,z)*(-sin(t))**5
            vs.append((x,y,z))
    vs.append((0,cy,cz-rz))
    for i in range(u):
        fs.append((0,1+i,1+(i+1)%u))
        for j in range(v-2):
            a=1+j*u+i;b=1+j*u+(i+1)%u;fs.append((a,a+u,b+u,b))
        fs.append((len(vs)-1,1+(v-2)*u+(i+1)%u,1+(v-2)*u+i))
    o=c.mesh('Sculpted face • cheeks & nose',vs,fs,c.skin,c.body,'head')
    base=c.skin.diffuse_color[:3];tint=o.data.color_attributes.new(name='SkinTint',type='FLOAT_COLOR',domain='POINT')
    for i,(x,y,z) in enumerate(vs):
        f=max(0,min(1,(cy-y)/.12));bl=.25*f*(g(x,z,.156,1.49,.061,.053)+g(x,z,-.156,1.49,.061,.053))+.13*f*g(x,z,0,1.50,.045,.032)
        tint.data[i].color=(*(base[j]*(1-bl)+(.92,.26,.17)[j]*bl for j in range(3)),1)
    # Face uses a private material; ears and hands keep base skin.
    m=c.skin.copy();m.name='Skin • sculpt tint';o.data.materials.clear();o.data.materials.append(m)
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Subsurface Weight'].default_value=.10;p.inputs['Subsurface Radius'].default_value=(1,.4,.21)
    attr=m.node_tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='SkinTint';m.node_tree.links.new(attr.outputs['Color'],p.inputs['Base Color'])
    for side in (-1,1):
        c.ell('Ear sculpt',(side*.252,-.055,1.53),(.048,.045,.077),c.skin,'head',rot=(0,side*.15,0))
        c.ell('Ear inner',(side*.267,-.086,1.535),(.024,.014,.046),c.blush,'head',rot=(0,side*.15,0))
        # Set eyes back into the sculpted socket; each layer retains the existing blink driver.
        ex=side*.102;ez=1.585;rzeye=.068 if elder else .076;rxeye=.064 if elder else .073
        ey=-.272
        c.ell('Eye white',(ex,ey,ez),(rxeye,.048,rzeye),c.white,'head')
        ix=ex+.008;iz=ez-.006
        c.ell('Iris rim',(ix,-.316,iz),(.045,.017,.052),c.dark,'head')
        c.ell('Iris',(ix,-.327,iz),(.043,.012,.049),c.iris,'head')
        c.ell('Pupil',(ix,-.339,iz),(.028,.008,.035),c.dark,'head')
        c.ell('Eye sparkle',(ix-.012,-.346,iz+.018),(.011,.004,.012),c.white,'head')
        c.ell('Eye sparkle small',(ix+.016,-.343,iz-.015),(.005,.004,.005),c.white,'head')
        # Upper/lower eyelid contours follow the edge of the exposed globe.
        for upper in (True,False):
            pts=[]
            for i in range(19):
                u0=-1+2*i/18;x=ex+rxeye*u0
                z=ez+(1 if upper else -1)*rzeye*.79*sqrt(max(0,1-u0*u0))
                y=min(front(x,z)-.002,ey-.021-.008*sqrt(max(0,1-u0*u0)))
                pts.append((x,y,z))
            sweep('Eyelid '+('upper' if upper else 'lower'),pts[::3],.007 if upper else .0045,.004,c.skin,taper=False)
            if upper:sweep('Upper lash',[(x,y-.006,z-.004) for x,y,z in pts[::3]],.0035,.0027,c.hair,taper=False)
        inner=1.690 if key!='FISH' else 1.655
        outer=1.666 if key!='FISH' else 1.695
        sweep('Sculpted eyebrow',[(side*.040,front(side*.040,inner)-.012,inner),(side*.089,front(side*.089,inner+.007)-.013,inner+.007),(side*.143,front(side*.143,outer+.012)-.014,outer+.012),(side*.181,front(side*.181,outer)-.009,outer)],.018 if elder else .013,.009,c.hair)
        for i in range(2):
            x=side*(.018+i*.013);z=1.482
            c.ell('Nostril',(x,front(x,z)-.002,z),(.004,.002,.003),c.mouth,'head')
    if not c.LITE and elder:
        crease=c.mat('Warm facial crease',tuple(v*.76 for v in base),.63)
        for side in (-1,1):
            for j in range(2):
                pts=[]
                for i in range(5):
                    t=i/4;x=side*(.165+.023*t);z=1.541-j*.013-.013*t
                    pts.append((x,front(x,z)-.003,z))
                sweep('Soft age crease',pts,.0025,.002,crease,taper=True)
    smile=-.010 if key=='FISH' else .022 if key in {'BAKER','GIANT','KID'} else .014
    points=[(.066*t,front(.066*t,1.447+smile*t*t)-.004,1.447+smile*t*t) for t in [-1,-.75,-.5,0,.5,.75,1]]
    sweep('Mouth',points,.005,.004,c.mouth,taper=False)
    lip=c.mat('Soft lip tone',tuple((x*.81+y*.19) for x,y in zip(base,(.60,.15,.12))),.46)
    c.ell('Mouth interior',(0,front(0,1.447)+.006,1.447),(.048,.010,.003),c.mouth,'head')
    sweep('Lower lip',[(x,front(x,z-.014)-.005,z-.014) for x,_,z in points],.006,.004,lip)
    if key in {'BOY','KID','GIRL'}:
        freckles=c.mat('Warm freckles',(.35,.13,.064),.7)
        for s in (-1,1):
            for i in range(6):
                x=s*(.119+.010*i);z=1.505+.011*sin(i*2.41)
                c.ell('Freckle',(x,front(x,z)-.002,z),(.0027,.0018,.0026),freckles,'head')

def hair(key):
    elder=key in {'SHOP','LIGHT','FISH'}
    cap=key in {'LIGHT','FISH','POST','BAKER'}
    c.ell('Scalp hair',(0,.008,1.69),(.259,.198,.174),c.hair,'head')
    if not cap:
        c.ell('Continuous hairline foundation',(0,-.144,1.779),(.234,.138,.087),c.hair,'head')
    hi=c.mat('Hair • warm strand variation',tuple(min(1,v*1.34+.008) for v in c.hair.diffuse_color[:3]),.43)
    if key=='GIRL':
        c.ell('Hair back',(0,.059,1.56),(.272,.191,.267),c.hair,'head')
        for s in (-1,1):
            for j in range(5):
                z=1.52-.053*j
                for k in range(2):
                    c.ell('Woven braid',(s*(.255+.016*(-1)**(j+k)),-.100-.022*k,z-.024*k),(.047,.054,.047),c.hair if k else hi,'head',rot=(0,s*.27,0))
            c.ell('Braid ribbon',(s*.254,-.09,1.255),(.05,.046,.022),c.amber,'head')
    # Stacked asymmetric locks, sweeping forward and sideways, tapered not rounded blobs.
    for i in range(7):
        x=-.19+i*.057
        if cap:
            points=[(x,.00,1.78),(x-.014,-.16,1.765),(x+.018,-.23,1.725),(x+.044,-.231,1.708)]
            w=.046;dep=.028
        else:
            points=[(x*.72,.065,1.80),(x-.035,-.100,1.84+.012*sin(i)),(x-.046,-.210,1.789+.022*sin(i*.8)),(x+.016,-.262,1.731+.025*cos(i*.9)),(x+.067,-.241,1.747+.019*sin(i))]
            w=.050;dep=.029
            if key=='BOY':points=[(x*.94,y-.018 if y<-.10 else y,z-.023) for x,y,z in points]
        sweep('Sculpted hair lock %02d'%i,points,w,dep,c.hair if i%3 else hi)
        q=[(x,y-.022,z+.006) for x,y,z in points[1:-1]]
        if len(q)>1:sweep('Hair flow detail',q,.004,.003,hi)
    for s in (-1,1):
        sweep('Temple swept hair',[(s*.173,.02,1.80),(s*.23,-.10,1.71),(s*.247,-.12,1.63),(s*.221,-.135,1.60)],.034,.031,c.hair)
    if elder:
        c.ell('Soft beard',(0,-.222,1.392),(.151,.076,.103),c.hair,'head')
        for s in (-1,1):
            for j in range(3):sweep('Beard sculpt',[(s*.025,-.286,1.37+j*.024),(s*.095,-.278,1.38+j*.025),(s*.142,-.244,1.42+j*.018)],.015,.014,hi)
            sweep('Moustache',[(0,-.327,1.472),(s*.055,-.321,1.459),(s*.112,-.288,1.48)],.022,.022,c.hair)
def hood():
    # An actual open-backed garment hood shell: the aperture is not a solid ellipsoid.
    rings=[(.256,.045,.060,1.56),(.223,.194,.202,1.565),(.125,.280,.310,1.565),(.018,.320,.338,1.56),(-.115,.309,.329,1.555),(-.197,.291,.306,1.556)]
    vs=[];fs=[];n=32 if c.LITE else 64
    for y,rx,rz,z in rings:
        for i in range(n):
            t=i*2*pi/n;vs.append((rx*cos(t),y,z+rz*sin(t)))
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs.append(tuple(reversed(range(n))))
    o=c.mesh('Rain hood • open cloth shell',vs,fs,c.yellow,c.body,'head')
    sol=o.modifiers.new('Hood textile thickness','SOLIDIFY');sol.thickness=.018
    sub=o.modifiers.new('Soft hood','SUBSURF');sub.levels=1 if c.LITE else 2;sub.render_levels=sub.levels
    pts=[(.293*cos(i*2*pi/n),-.196,1.556+.308*sin(i*2*pi/n)) for i in range(n+1)]
    c.line('Hood opening binding',pts,.021,c.yellow,c.body,'head')
    c.line('Hood stitched edge',[(x*1.028,y-.009,1.556+(z-1.556)*1.025) for x,y,z in pts],.003,c.amber,c.body,'head')
    c.line('Hood inner binding',[(x*.95,y+.011,1.556+(z-1.556)*.95) for x,y,z in pts],.013,c.amber,c.body,'head')
    c.line('Hood centre seam',[(0,y+.006,z+rz*.99) for y,rx,rz,z in rings],.005,c.amber,c.body,'head')

def backpack():
    leather=c.mat('Weathered brown backpack',(.123,.061,.031),.49);trim=c.mat('Leather edges',(.058,.027,.012),.61)
    surface(leather,62,.19,.004,.13)
    roundbox('Backpack body',(0,.245,.98),(.183,.105,.221),leather,'torso',c.prop,.055)
    roundbox('Backpack flap',(0,.335,1.085),(.183,.035,.103),leather,'torso',c.prop,.034)
    roundbox('Backpack front pocket',(0,.347,.91),(.129,.028,.083),leather,'torso',c.prop,.022)
    for s in (-1,1):
        sweep('Backpack shoulder strap',[(s*.112,.235,1.16),(s*.148,.037,1.225),(s*.148,-.139,1.17),(s*.158,-.184,1.04),(s*.17,-.177,.92)],.025,.013,trim,'torso',c.prop,taper=False)
        roundbox('Backpack clasp',(s*.084,.377,1.043),(.023,.009,.038),c.button,'torso',c.prop,.007)
    sweep('Backpack top handle',[(-.063,.22,1.19),(0,.24,1.255),(.063,.22,1.19)],.014,.012,trim,'torso',c.prop,taper=False)
def fingers():
    # Each digit uses independently weighted proximal/distal joints.
    remove_prefix(('Hand.','Thumb.'),'hand.L');remove_prefix(('Hand.','Thumb.'),'hand.R')
    for sid,s in [('L',1),('R',-1)]:
        zone='hand.'+sid
        c.ell('Hand.'+sid,(s*.752,0,1.17),(.061,.049,.043),c.skin,zone)
        for j in range(4):
            y=-.034+j*.022;end=.847-(abs(1.4-j)*.011)
            digit=f'finger{j+1}.'+sid
            sweep('Finger '+str(j+1)+'.'+sid,[(s*.769,y,1.17),(s*.804,y-.003,1.17),(s*end,y-.004,1.163)],.0127,.011,c.skin,digit,taper=False)
            c.ell('Finger tip',(s*end,y-.004,1.163),(.013,.012,.011),c.skin,digit)
        sweep('Thumb.'+sid,[(s*.745,-.037,1.158),(s*.766,-.058,1.139),(s*.788,-.064,1.143)],.016,.015,c.skin,'thumb.'+sid,taper=False)
def details(key):
    if key=='BOY':
        remove_prefix(('Patch pocket.',))
        for s in (-1,1):
            roundbox('Tailored bellows pocket',(s*.138,-.160,.765),(.087,.034,.077),c.yellow_light,'torso',bevel=.019)
            roundbox('Pocket flap',(s*.138,-.192,.816),(.090,.015,.025),c.yellow,'torso',bevel=.013)
            c.ell('Pocket snap',(s*.138,-.210,.806),(.010,.006,.010),c.button,'torso')
            c.line('Pocket top stitching',[(s*.138-.074,-.201,.82),(s*.138+.074,-.201,.82)],.0028,c.amber,c.body,'torso')
    elif key in {'SHOP','BAKER'}:
        roundbox('Apron utility pocket',(.075,-.211,.752),(.088,.012,.062),c.yellow_light,'torso',c.prop,.015)
        c.line('Apron pocket seam',[(-.007,-.229,.799),(.153,-.229,.799)],.004,c.amber,c.prop,'torso')
    elif key not in {'DOG','CAT','OWL'}:
        for s in (-1,1):
            if key in {'POST','FISH','LIGHT'}:
                roundbox('Chest pocket',(s*.134,-.151,1.04),(.066,.018,.057),c.yellow_light,'torso',bevel=.012)
                roundbox('Pocket flap',(s*.134,-.172,1.078),(.068,.009,.018),c.yellow,'torso',bevel=.008)
                c.ell('Pocket stud',(s*.134,-.184,1.071),(.009,.005,.009),c.button,'torso')
            c.line('Cuff stitch.'+str(s),[(s*.676,-.060,1.134),(s*.676,-.067,1.17),(s*.676,-.06,1.206)],.0035,c.yellow_light,c.body,'forearm.'+('L' if s==1 else 'R'))
def animal_detail(key):
    # Furry / feathered silhouette with individual overlapping tapered tufts.
    fur=c.skin if key!='OWL' else c.hair
    for s in (-1,1):
        for j in range(7):
            z=1.36+j*.058;x=s*(.237+.039*sin(pi*j/6))
            sweep('Silhouette tuft',[(x*.90,-.090,z+.035),(x+s*.035,-.103,z+.016),(x+s*.060,-.079,z-.024)],.035 if key=='DOG' else .023,.027,fur)
        if key=='OWL':
            for j in range(5):
                x=s*(.32+j*.082)
                sweep('Layered wing coverts',[(x,.005,1.22),(x+s*.018,-.078,1.16),(x+s*.06,-.043,1.103)],.039,.023,c.hair,'upper_arm.'+('L' if s==1 else 'R') if j<2 else 'forearm.'+('L' if s==1 else 'R'))
    if key=='DOG':
        for j in range(9):
            t=j*2*pi/9
            sweep('Chest fur',[(.13*cos(t),-.18,.94+.16*sin(t)),(.17*cos(t),-.236,.94+.17*sin(t)),(.18*cos(t),-.22,.89+.20*sin(t))],.042,.022,c.skin,'torso')
def refine(key):
    # Surface texture on clothes, hair, rubber and skin before sculpt details.
    for mat,scale,strength,dist,var in [(c.yellow,105,.17,.006,.12),(c.amber,90,.14,.005,.12),(c.yellow_light,105,.13,.004,.08),(c.denim,130,.20,.005,.1),(c.boot,75,.10,.003,.08),(c.hair,76,.12,.004,.16),(c.skin,95,.05,.002,.055)]:
        surface(mat,scale,strength,dist,var)
    c.skin.node_tree.nodes.get('Principled BSDF').inputs['Subsurface Weight'].default_value=.07
    if key in {'DOG','CAT','OWL'}:
        animal_detail(key)
        if not c.LITE:premium_finish(key)
        return
    remove_prefix(('Face','Cheek','Ear','Eye white','Iris','Pupil','Eye sparkle','Worried brow','Brow','Button nose','Nose','Small shy smile','Mouth','Hair base','Hair tuft','Hair cap','Hair silhouette','Braided side','Braid segment','Side swept fringe','Beard','Moustache','Sideburn'),'head')
    if key=='BOY':remove_prefix(('Hood','Hood lining'),'head');hood()
    eye_colors={'GIRL':(.16,.30,.18),'SHOP':(.15,.24,.29),'LIGHT':(.10,.20,.27),'FISH':(.20,.16,.08),'KID':(.24,.12,.07),'GIANT':(.28,.18,.07),'POST':(.12,.23,.20)}
    if key in eye_colors:
        c.iris.diffuse_color=(*eye_colors[key],1);c.iris.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*eye_colors[key],1)
    face_shape(key);hair(key);fingers();details(key)
    if not c.LITE: premium_finish(key)

def premium_finish(key):
    """Fine materials and restrained sewn details on the higher-resolution library."""
    p=c.iris.node_tree.nodes.get('Principled BSDF')
    rgb=tuple(p.inputs['Base Color'].default_value[:3])
    nt=c.iris.node_tree
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=12
    noise.inputs['Detail'].default_value=3
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(*(v*.50 for v in rgb),1)
    ramp.color_ramp.elements[1].color=(*(min(1,v*1.65+.025) for v in rgb),1)
    nt.links.new(noise.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],p.inputs['Base Color'])
    p.inputs['Coat Weight'].default_value=.24;p.inputs['Coat Roughness'].default_value=.14
    c.white.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.15
    if key in {'DOG','CAT','OWL'}:
        if key=='OWL':
            # Feather accents remain head/wing weighted rather than independent objects.
            for side in (-1,1):
                for j in range(3):
                    x=side*(.07+j*.045)
                    sweep('Facial feather detail',[(x,-.306,1.47),(x+side*.022,-.318,1.45),(x+side*.042,-.296,1.43)],.012,.009,c.hair,'head')
        return
    # Small double seams and cuff details on the tailored clothes.
    for sid,side in [('L',1),('R',-1)]:
        for j in range(2):
            x=side*(.68+j*.012)
            pts=[(x,.073*cos(i*pi/16),1.17+.073*sin(i*pi/16)) for i in range(33)]
            c.line('Cuff topstitch '+sid,pts,.0018,c.yellow_light,c.body,'forearm.'+sid)
        for j in range(3):
            # Rubber tread relief along the outer sole.
            y=-.145+j*.055
            c.ell('Sole tread '+sid,(side*.253,y,.035),(.015,.019,.012),c.sole,'foot.'+sid)
    if key=='BOY':
        # Raincoat has a subtle clear protective finish, not metallic plastic.
        p=c.yellow.node_tree.nodes.get('Principled BSDF');p.inputs['Coat Weight'].default_value=.24;p.inputs['Coat Roughness'].default_value=.29
    else:
        c.yellow.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value=.23
