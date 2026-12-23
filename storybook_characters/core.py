"""Shared Shy Boy procedural geometry and fitted rig functions."""
import bpy
import addon_utils
import math
import argparse
import sys
from pathlib import Path
from mathutils import Vector, Euler
from math import sin, cos, pi

LITE=False

def active(o):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    o.hide_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o

def move(o, col):
    if col in o.users_collection and len(o.users_collection)==1: return o
    for c in list(o.users_collection):
        if c!=col:c.objects.unlink(o)
    if col not in o.users_collection:col.objects.link(o)
    return o

def collection(name):
    c = bpy.data.collections.new(name)
    root_col.children.link(c)
    return c

def mat(name, rgb, rough=.38, metal=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    return m

def finish(o, name, material, col, zone=None, smooth=True):
    o.name = name
    move(o, col)
    if material: o.data.materials.append(material)
    if smooth:
        for f in o.data.polygons: f.use_smooth = True
    if zone: skin_parts.append((o, zone))
    return o

def ell(name, loc, scale, material, zone=None, col=None, rot=None):
    # Direct mesh creation avoids expensive global operator/depsgraph updates.
    u,v=(12,8) if LITE and max(scale)<.085 else (16,10) if LITE and max(scale)<.26 else (24,16)
    verts=[(0,0,scale[2])]
    for j in range(1,v):
        th=pi*j/v
        verts.extend((scale[0]*sin(th)*cos(2*pi*i/u),scale[1]*sin(th)*sin(2*pi*i/u),scale[2]*cos(th)) for i in range(u))
    verts.append((0,0,-scale[2]))
    faces=[]
    for i in range(u):
        faces.append((0,1+i,1+(i+1)%u))
        for j in range(v-2):
            k=1+j*u+i; k2=1+j*u+(i+1)%u
            faces.append((k,k+u,k2+u,k2))
        faces.append((len(verts)-1,1+(v-2)*u+(i+1)%u,1+(v-2)*u+i))
    if rot:
        m=Euler(rot).to_matrix();verts=[m@Vector(p) for p in verts]
    o=mesh(name,verts,faces,material,col or body,zone)
    o.location=loc
    return o

def mesh(name, verts, faces, material, col, zone=None, smooth=True):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces); m.update()
    o = bpy.data.objects.new(name, m); col.objects.link(o)
    return finish(o, name, material, col, zone, smooth)

def tube(name, rings, axis, material, zone, col=None, n=40, sub=1):
    # rings = (axis position, center on transverse axes 1/2, radii 1/2).
    if LITE:n=min(n,24);sub=0
    v=[]; f=[]
    for t,a,b,r1,r2 in rings:
        for i in range(n):
            u=2*pi*i/n
            q=(t,a+r1*cos(u),b+r2*sin(u))
            v.append(q if axis=='X' else (q[1],q[2],q[0]))
    for j in range(len(rings)-1):
        for i in range(n):
            k=j*n+i; k2=j*n+(i+1)%n
            f.append((k,k2,k2+n,k+n))
    f.extend([tuple(reversed(range(n))), tuple(range((len(rings)-1)*n,len(rings)*n))])
    o=mesh(name,v,f,material,col or body,zone)
    if rings[-1][0]<rings[0][0]:
        # Reverse polygon winding for mirrored/descending tubes.
        import bmesh
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    if sub:
        mod=o.modifiers.new("Soft tailoring", 'SUBSURF'); mod.levels=sub; mod.render_levels=sub
    return o

def line(name, pts, radius, material, col, zone=None):
    if LITE and len(pts)>25:pts=list(pts[::2])+([pts[-1]] if pts[-1]!=pts[::2][-1] else [])
    v=[];f=[];n=6 if LITE else 8
    for j,coord in enumerate(pts):
        p=Vector(coord); t=(Vector(pts[min(j+1,len(pts)-1)])-Vector(pts[max(j-1,0)])).normalized()
        if t.length<.001:t=Vector((0,0,1))
        ref=Vector((0,0,1)) if abs(t.z)<.90 else Vector((0,1,0))
        a=t.cross(ref).normalized();b=t.cross(a).normalized()
        for i in range(n):
            ang=i*2*pi/n;v.append(p+radius*(a*cos(ang)+b*sin(ang)))
    for j in range(len(pts)-1):
        for i in range(n):
            k=j*n+i;k2=j*n+(i+1)%n;f.append((k,k2,k2+n,k+n))
    f.extend([tuple(reversed(range(n))),tuple(range((len(pts)-1)*n,len(pts)*n))])
    return mesh(name,v,f,material,col,zone)

def smoothstep(x):
    x=max(0.,min(1.,x)); return x*x*(3-2*x)

# Character faces -Y; left side is +X. Seven torso/head segments follow Basic Human.
Z=[.64,.77,.91,1.06,1.22,1.30,1.38,1.82]
def skeleton_specs():
    d={}
    for i in range(7):
        key="spine" if not i else f"spine.{i:03d}"
        prev=None if not i else ("spine" if i==1 else f"spine.{i-1:03d}")
        d[key]=((0,0,Z[i]),(0,0,Z[i+1]),prev)
    for side,s in [('L',1),('R',-1)]:
        def add(n,h,t,p): d[n+'.'+side]=(h,t,p)
        def x(a,y,z): return (s*a,y,z)
        add('pelvis',x(0,0,.64),x(.13,0,.74),'spine')
        add('breast',x(.10,.025,1.08),x(.10,-.10,1.08),'spine.003')
        add('shoulder',x(.035,0,1.17),x(.245,0,1.17),'spine.003')
        add('upper_arm',x(.245,0,1.17),x(.47,.035,1.17),'shoulder.'+side)
        add('forearm',x(.47,.035,1.17),x(.70,0,1.17),'upper_arm.'+side)
        add('hand',x(.70,0,1.17),x(.84,0,1.17),'forearm.'+side)
        add('thigh',x(.135,0,.69),x(.14,-.035,.42),'spine')
        add('shin',x(.14,-.035,.42),x(.15,.015,.14),'thigh.'+side)
        add('foot',x(.15,.015,.14),x(.15,-.115,.05),'shin.'+side)
        add('toe',x(.15,-.115,.05),x(.15,-.23,.05),'foot.'+side)
        add('heel.02',x(.08,.085,.035),x(.22,.085,.035),'foot.'+side)
    return d

def simple_armature():
    a=bpy.data.armatures.new(label+" FK skeleton")
    o=bpy.data.objects.new(label+" | custom FK",a); rig_col.objects.link(o)
    active(o); bpy.ops.object.mode_set(mode='EDIT')
    for n,(h,t,p) in specs.items():
        b=a.edit_bones.new(n); b.head=h; b.tail=t
        if p: b.parent=a.edit_bones[p]
        b.use_deform=not n.startswith(('heel','breast','pelvis','shoulder'))
    bpy.ops.object.mode_set(mode='OBJECT'); o.show_in_front=True
    return o

def enable_rigify():
    if hasattr(bpy.types.PoseBone, 'rigify_type'):
        # A partially registered add-on can still lack preferences.
        if any('rigify' in a.module for a in bpy.context.preferences.addons):
            return True
    modules=[m.__name__ for m in addon_utils.modules() if getattr(m,'bl_info',{}).get('name')=='Rigify']
    for name in modules:
        try:
            addon_utils.enable(name, default_set=True)
            if name in bpy.context.preferences.addons: return True
        except Exception as exc: print("Rigify enable:",exc)
    return False

def rigify_armature():
    if not enable_rigify(): raise RuntimeError("Rigify add-on not enabled")
    bpy.ops.object.armature_basic_human_metarig_add()
    m=bpy.context.object; m.name=label+" | metarig"; move(m,rig_col)
    m.location=(0,0,0); m.show_in_front=True
    active(m); bpy.ops.object.mode_set(mode='EDIT')
    eb=m.data.edit_bones
    # Disconnect while assigning endpoints; restore connection flags after all edits.
    connected={b.name:b.use_connect for b in eb}
    for b in eb: b.use_connect=False
    for n,(h,t,p) in specs.items():
        if n not in eb:
            bpy.ops.object.mode_set(mode='OBJECT')
            raise RuntimeError("Unexpected Basic Human template: "+n)
        b=eb[n]; b.head=h; b.tail=t
        if n.startswith(('upper_arm','forearm','hand')):
            b.align_roll(Vector((0,0,1)))
    for b in eb:
        b.use_connect=connected[b.name]
    bpy.ops.object.mode_set(mode='OBJECT')
    active(m); before=set(scene.objects)
    result=bpy.ops.pose.rigify_generate()
    if 'FINISHED' not in result: raise RuntimeError("Rigify did not finish")
    targets=[o for o in scene.objects if o not in before and o.type=='ARMATURE' and any(b.name.startswith('DEF-') for b in o.data.bones)]
    if len(targets)!=1: raise RuntimeError("Generated deform rig not found")
    r=targets[0]; r.name=label+" | Rigify controls"; move(r,rig_col); r.show_in_front=True
    m.hide_set(True); m.hide_render=True
    return r

def build_model():
    # Seamless-profile coat shell: continuous rings from hem to collar.
    tube("Raincoat • tailored body",[
        (.57,0,0,.245,.165),(.585,0,0,.27,.18),(.64,0,0,.275,.18),
        (.76,0,0,.255,.172),(.90,0,0,.225,.16),(1.03,0,0,.23,.152),
        (1.13,0,.003,.247,.15),(1.19,0,.005,.22,.13),
        (1.23,0,.007,.13,.105),(1.25,0,.007,.095,.09)],'Z',yellow,'torso')
    tube("Hem piping",[(.575,0,0,.254,.174),(.583,0,0,.275,.186),(.600,0,0,.275,.186),(.607,0,0,.258,.178)],'Z',amber,'torso',sub=1)
    ell("Collar",(0,0,1.235),(.13,.108,.06),amber,'torso')
    ell("Neck",(0,0,1.28),(.083,.075,.12),skin,'head')
    # Hood is a soft sculpted back shell; its visible yellow rim frames the hair and cheeks.
    ell("Hood",(0,.045,1.55),(.325,.265,.345),yellow,'head')
    ell("Hood lining",(0,-.055,1.55),(.296,.211,.313),amber,'head')
    ell("Face",(0,-.087,1.56),(.267,.221,.293),skin,'head')
    # Face shapes deliberately simple and expressive, all head-weighted.
    for s in (-1,1):
        ell("Cheek blush",(s*.163,-.274,1.49),(.052,.014,.027),blush,'head',rot=(0,s*.16,s*.18))
        ell("Ear",(s*.258,-.075,1.53),(.042,.045,.068),skin,'head')
        ell("Ear inset",(s*.273,-.112,1.53),(.022,.015,.038),blush,'head')
        ell("Eye white",(s*.105,-.282,1.578),(.070,.039,.084),white,'head')
        ell("Iris",(s*.103,-.317,1.568),(.043,.019,.052),iris,'head')
        ell("Pupil",(s*.103,-.332,1.568),(.024,.012,.033),dark,'head')
        ell("Eye sparkle",(s*.103-.013,-.343,1.588),(.013,.007,.014),white,'head')
        pts=[(s*(.052+t*.108),-.292+(.025*t),1.696-.038*t+.012*sin(pi*t)) for t in [i/16 for i in range(17)]]
        line("Worried brow",pts,.011,hair,body,'head')
    ell("Button nose",(0,-.300,1.505),(.046,.046,.039),skin,'head')
    line("Small shy smile",[(.060*t,-.294+.017*abs(t),1.454+.018*t*t) for t in [i/12 for i in range(-12,13)]],.009,mouth,body,'head')
    ell("Hair base",(0,-.07,1.755),(.249,.188,.122),hair,'head')
    for i,(x,y,z,rx,rz,ang) in enumerate([(-.169,-.192,1.747,.085,.098,-.43),(-.089,-.235,1.755,.076,.108,-.46),(-.003,-.246,1.765,.075,.098,-.45),(.075,-.23,1.778,.078,.081,-.52),(.15,-.17,1.77,.079,.068,-.52)]):
        ell(f"Hair tuft {i+1}",(x,y,z),(rx,.052,rz),hair,'head',rot=(0,ang,0))
    # Side limbs, cuffs, boots. Each sleeve and trouser leg is continuous at the joint.
    for side,s in [('L',1),('R',-1)]:
        def e(name,x,y,z,sc,m,zne,rot=None):
            return ell(name+"."+side,(s*x,y,z),sc,m,zne+"."+side,rot=rot)
        r=[(.18,0,1.17,.105,.106),(.23,0,1.17,.11,.107),(.32,.012,1.17,.099,.092),
           (.42,.029,1.17,.085,.082),(.47,.034,1.17,.083,.080),
           (.52,.027,1.17,.081,.077),(.63,.012,1.17,.069,.069),(.69,0,1.17,.064,.062),(.705,0,1.17,.061,.059)]
        tube("Raincoat sleeve."+side,[(s*x,y,z,a,b) for x,y,z,a,b in r],'X',yellow,"arm."+side)
        tube("Cuff."+side,[(s*x,0,1.17,a,a) for x,a in [(.66,.066),(.67,.074),(.70,.071),(.71,.060)]],'X',amber,"forearm."+side)
        e("Hand",.766,0,1.17,(.085,.052,.055),skin,'hand')
        e("Thumb",.735,-.040,1.137,(.033,.026,.042),skin,'hand',rot=(0,s*.36,0))
        r=[(.20,s*.15,.015,.083,.075),(.31,s*.147,.01,.084,.078),(.42,s*.14,-.035,.087,.084),(.53,s*.138,-.019,.094,.089),(.66,s*.135,0,.108,.098),(.74,s*.135,0,.10,.09)]
        tube("Trouser leg."+side,r,'Z',denim,"leg."+side)
        tube("Boot shaft."+side,[(z,s*.15,y,a,b) for z,y,a,b in [(.07,.01,.099,.10),(.12,.014,.102,.102),(.24,.013,.099,.092),(.31,.012,.108,.099),(.335,.012,.11,.1)]],'Z',boot,"shin."+side)
        tube("Boot cuff."+side,[(z,s*.15,.012,a,b) for z,a,b in [(.303,.11,.102),(.317,.118,.109),(.34,.118,.108),(.35,.106,.099)]],'Z',amber,"shin."+side)
        e("Boot toe",.15,-.075,.082,(.115,.172,.073),boot,"foot")
        e("Rubber sole",.15,-.075,.035,(.122,.18,.033),sole,"foot")
        ell("Patch pocket."+side,(s*.146,-.146,.785),(.083,.033,.073),yellow_light,'torso',rot=(0,s*.12,0))
    # Front placket and buttons conform to the coat's taper.
    line("Coat placket",[(0,-y,z) for z,y in [(.61,.182),(.74,.175),(.90,.162),(1.05,.157),(1.18,.141)]],.012,amber,body,'torso')
    for z,y in [(.70,.18),(.83,.17),(.97,.162),(1.10,.156)]:
        ell("Raincoat snap",(0,-y-.013,z),(.023,.013,.023),button,'torso')
        ell("Snap highlight",(-.006,-y-.025,z+.007),(.005,.003,.005),yellow_light,'torso')

def build_umbrella():
    root=bpy.data.objects.new("Umbrella | independent prop",None); prop.objects.link(root)
    root.empty_display_type='PLAIN_AXES'; root.empty_display_size=.12
    center=Vector((1.12,0,0)); radius=.28
    # Each fabric panel is a separate softly scalloped surface.
    for k in range(8):
        vs=[]; fs=[]; ns,nr=(5,5) if LITE else (10,9)
        for j in range(nr+1):
            t=j/nr; r=.005+(radius-.005)*t
            for i in range(ns+1):
                u=i/ns; ang=(k+u)*pi/4
                rr=r*(1-.045*sin(pi*u)*t*t)
                z=1.44-.17*t**1.65+.018*sin(pi*u)*t*t
                vs.append((center.x+rr*cos(ang),rr*sin(ang),z))
        for j in range(nr):
            for i in range(ns):
                a=j*(ns+1)+i; fs.append((a,a+ns+1,a+ns+2,a+1))
        o=mesh("Canopy panel %02d"%(k+1),vs,fs,umb1 if k%2==0 else umb2,prop)
        if not LITE:
            sol=o.modifiers.new("Fabric thickness",'SOLIDIFY'); sol.thickness=.003
        pts=[(center.x+(.005+(radius-.005)*t)*cos(k*pi/4),(.005+(radius-.005)*t)*sin(k*pi/4),1.437-.17*t**1.65) for t in [i/24 for i in range(25)]]
        line("Canopy rib",pts,.004,metal,prop)
    line("Umbrella shaft",[(center.x,0,.72),(center.x,0,1.47)],.009,metal,prop)
    line("Curved handle",[(center.x+.05-.05*cos(t),0,.72-.05*sin(t)) for t in [i*pi/35 for i in range(36)]],.016,sole,prop)
    ell("Umbrella finial",(center.x,0,1.45),(.014,.014,.033),metal,col=prop)
    for o in list(prop.objects):
        if o!=root: o.parent=root
    return root

def deform_names(rig, base):
    prefix="DEF-" if any(b.name.startswith("DEF-") for b in rig.data.bones) else ""
    base=prefix+base
    return [b for b in rig.data.bones if b.use_deform and (b.name==base or (b.name.startswith(base+'.') and b.name[len(base)+1:].isdigit()))]

def segment_distance(p,b):
    a=b.head_local; d=b.tail_local-a
    t=max(0.,min(1.,(p-a).dot(d)/max(d.length_squared,1e-12)))
    return (p-a-d*t).length

def bind(rig):
    bpy.context.view_layer.update()
    for obj,zone in skin_parts:
        # Explicit per-region groups prevent cross-limb weights and unweighted props.
        suffix=zone[-2:] if zone.endswith(('.L','.R')) else ''
        kind=zone[:-2] if suffix else zone
        if kind=='head': names=['spine.006']
        elif kind=='torso': names=['spine','spine.001','spine.002','spine.003','spine.004']
        elif kind=='arm': names=['upper_arm'+suffix,'forearm'+suffix]
        elif kind=='leg': names=['thigh'+suffix,'shin'+suffix]
        elif kind.startswith(('finger','thumb')): names=[kind+'.01'+suffix,kind+'.02'+suffix]
        else: names=[kind+suffix]
        # spine names are exact; limbs include any numbered Rigify twist segments.
        bones=[]
        for n in names:
            if n.startswith(('spine','tail.')):
                exact=('DEF-' if 'DEF-spine' in rig.data.bones else '')+n
                b=rig.data.bones.get(exact)
                if b and b.use_deform: bones.append(b)
            else: bones.extend(deform_names(rig,n))
        if not bones: raise RuntimeError("Missing deform target for "+zone)
        # Cache actual deform groups; normalized inverse-distance blend for connected garment parts.
        groups={b.name:obj.vertex_groups.new(name=b.name) for b in bones}
        wmat=obj.matrix_world.copy()
        for v in obj.data.vertices:
            p=wmat@v.co
            if len(bones)==1: weights=[(bones[0],1.)]
            else:
                nearest=sorted(bones,key=lambda b:segment_distance(p,b))[:2]
                ds=[segment_distance(p,b) for b in nearest]
                vals=[1/(d*d+.0012) for d in ds]
                weights=[(b,w/sum(vals)) for b,w in zip(nearest,vals)]
            for b,w in weights: groups[b.name].add([v.index],w,'REPLACE')
        obj.parent=rig; obj.matrix_world=wmat
        mod=obj.modifiers.new("Character skin",'ARMATURE'); mod.object=rig; mod.use_deform_preserve_volume=True

