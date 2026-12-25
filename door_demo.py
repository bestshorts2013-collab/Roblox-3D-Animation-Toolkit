"""A short, editable 3D mystery for Blender 4.3+. No extra files needed.

In Blender, choose Scripting > Open, select door_demo.py and click Run Script.
In the Layout workspace press Numpad 0 for the camera, then Space to play.
Run from the UI to create a new scene. This script never deletes your objects,
saves your project or starts rendering. Save a .blend file yourself to keep it.

Change the colors, timing and camera shots below to create your own story.
The scene is vertical, 1080 x 1920, at 24 frames per second.
"""
import math
import bpy
from mathutils import Vector

FPS = 24
LAST_FRAME = 96
RED_HOODIE = "DC183A"
WHITE_HOODIE = "E6F3FF"

scene = bpy.data.scenes.new("The second visitor")
if bpy.context.window:
    bpy.context.window.scene = scene
scene.frame_start = 1
scene.frame_end = LAST_FRAME
scene.render.fps = FPS
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = False
scene.render.use_persistent_data = True
scene.world = bpy.data.worlds.new("Midnight")
scene.world.color = (0.08, 0.11, 0.19)
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
rad = math.radians
materials = {}


def material(hex_color, glow=0):
    """Reuse materials for parts that share a color and emission strength."""
    key = (hex_color, glow)
    if key in materials:
        return materials[key]
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgba = tuple(v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb) + (1,)
    mat = bpy.data.materials.new("Color " + hex_color)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = .46
    if glow:
        shader.inputs["Emission Color"].default_value = rgba
        shader.inputs["Emission Strength"].default_value = glow
    materials[key] = mat
    return mat


def node(name, pos, parent=None, data=None):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = pos
    if data is None:
        obj.empty_display_size = .08
    return obj


def box(name, pos, size, color, bevel=.025, parent=None, glow=0):
    """Create a beveled toy block, with dimensions baked into the mesh."""
    x, y, z = (s / 2 for s in size)
    verts = [(a*x, b*y, c*z) for c in (-1, 1)
             for a, b in ((-1,-1), (1,-1), (1,1), (-1,1))]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5),
             (2,3,7,6), (3,0,4,7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = node(name, pos, parent, mesh)
    mesh.materials.append(material(color, glow))
    if bevel:
        edge = obj.modifiers.new("Soft edges", 'BEVEL')
        edge.width = min(bevel, min(size) * .48)
        edge.segments = 4
        edge.harden_normals = True
        obj.modifiers.new("Face normals", 'WEIGHTED_NORMAL')
    return obj


def oval(name, pos, size, color, parent, glow=0):
    """Front-facing oval for a glossy cartoon face decal."""
    points = 40
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(size[0]*math.cos(i*math.tau/points), 0,
                       size[1]*math.sin(i*math.tau/points)) for i in range(points)],
                     [], [list(range(points))])
    mesh.update()
    mesh.materials.append(material(color, glow))
    return node(name, pos, parent, mesh)


def stroke(name, pts, width, color, parent):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = width
    data.bevel_resolution = 3
    data.use_fill_caps = True
    line = data.splines.new('BEZIER')
    line.bezier_points.add(len(pts) - 1)
    for p, co in zip(line.bezier_points, pts):
        p.co = co
        p.handle_left_type = p.handle_right_type = 'AUTO'
    data.materials.append(material(color))
    return node(name, (0,0,0), parent, data)


def animate(obj, prop, keys):
    for frame, value in keys:
        setattr(obj, prop, value)
        obj.keyframe_insert(data_path=prop, frame=frame)


def turn(obj, keys):
    animate(obj, "rotation_euler", [(frame, tuple(map(rad, angles)))
                                    for frame, angles in keys])


def light(name, pos, color, energy, size, aim=None):
    data = bpy.data.lights.new(name, 'AREA' if aim else 'POINT')
    data.color = color
    data.energy = energy
    lamp = node(name, pos, data=data)
    if aim:
        data.shape = 'DISK'
        data.size = size
        lamp.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    else:
        data.shadow_soft_size = size
    return lamp


def actor(name, pos, hoodie, visitor=False):
    """Build a jointed character in local coordinates; return the pose controls."""
    root = node(name, pos)
    torso = node("Spine", (0,0,.81), root)
    head = node("Neck", (0,0,1.04), torso)
    hair, dark, skin = "532419", "2A1113", "FFCA91"
    box("Sweatshirt", (0,0,.45), (.96,.57,.99), hoodie, .095, torso)
    box("Hood", (0,.21,.9), (1.03,.44,.32), hoodie, .12, torso)
    box("Pocket", (0,-.294,.245), (.61,.065,.30), hoodie, .03, torso)
    box("Neck joint", (0,0,.975), (.44,.4,.26), skin, .07, torso)
    box("Face", (0,0,.49), (1.17,.92,1.08), skin, .115, head)
    box("Hair back", (0,.36,.33), (1.36,.52,1.6), hair, .15, head)
    box("Hair crown", (0,.015,1), (1.34,1.11,.36), hair, .13, head)
    arms = []
    for side in (-1,1):
        x = side*.242
        box("Denim", (x,0,.47), (.465,.49,.79), "293351", .05, root)
        box("Trainer", (x,-.06,.135), (.485,.69,.245), hoodie, .06, root)
        box("Rubber sole", (x,-.06,.052), (.488,.695,.104), "F6EFE8", .025, root)
        arm = node("Shoulder", (.59*side,0,.765), torso)
        arms.append(arm)
        box("Sleeve", (0,0,-.285), (.335,.48,.86), hoodie, .075, arm)
        box("Cuff", (0,0,-.67), (.34,.49,.12), hoodie, .03, arm)
        box("Hand", (0,0,-.828), (.31,.415,.265), skin, .065, arm)
        box("Drawstring", (side*.105,-.30,.74), (.036,.04,.32), "FFFEF6", .017, torso)
        box("Long lock", (side*.588,-.277,.305), (.173,.43,1.50), hair, .08, head)
        bang = box("Fringe", (side*.293,-.475,.99), (.706,.236,.227), hair, .085, head)
        bang.rotation_euler.y = rad(side*10)
        eye = node("Eyelid", (x,-.466,.515), head)
        oval("Outline", (0,0,0), (.119,.169), dark, eye)
        oval("White", (0,-.003,0), (.105,.15), "FFFAF1", eye)
        gaze = -.018 if visitor else .012
        oval("Iris", (gaze,-.006,-.005), (.084,.133), "8F4625", eye)
        oval("Pupil", (gaze,-.009,.008), (.066,.103), "220E16", eye)
        oval("Catchlight", (-.028,-.012,.07), (.033,.047), "FFFFFF", eye, .45)
        oval("Glint", (.041,-.013,-.064), (.014,.019), "FFFFFF", eye, .5)
        for h in (0,.049):
            stroke("Lash", [(side*.092,-.005,.074-h),
                            (side*.156,-.005,.123-h)], .009, dark, eye)
        oval("Cheek", (side*.325,-.465,.303), (.104,.042), "FC967F", head)
        brow = stroke("Brow", [(-.115,0,0), (0,0,.025), (.115,0,0)], .021,dark,head)
        brow.location = (x,-.478,.749)
        if not visitor:
            turn(brow, [(1,(0,0,0)), (21,(0,0,0)), (29,(0,side*18,0))])
        blink = 78 if visitor else 12
        animate(eye, "scale", [(blink-2,(1,1,1)), (blink,(1,1,.04)),
                               (blink+2,(1,1,1))])
    if visitor:
        stroke("Smile", [(-.135,-.475,.246), (0,-.475,.177),
                        (.135,-.475,.246)], .018,dark,head)
    else:
        mouth = oval("Gasp", (0,-.466,.21), (.085,.089), dark, head)
        animate(mouth,"scale",[(1,(1.13,1,.17)),(22,(1.13,1,.17)),(27,(1,1,1.06))])
    return root, torso, head, arms


def hallway():
    for k in range(-9,10):
        box("Floorboard", (k*.51,-.5,-.05), (.504,13,.1),
            "674636" if k%2 else "79503C", .009)
    for side in (-1,1):
        box("Wall", (side*3.65,.17,2.7), (4.9,.26,5.4), "174650")
        box("Door jamb", (side*1.235,0,2.195), (.17,.36,4.39), "E4C294")
        box("Baseboard", (side*3.7,-.015,.145), (4.8,.14,.29), "B59674")
        for i in range(9):
            box("Batten", (side*(1.56+i*.36),.022,2.2), (.045,.05,4.4), "25535E", .01)
    box("Wall above", (0,.17,4.96), (2.5,.26,1.0), "174650")
    box("Lintel", (0,0,4.43), (2.66,.35,.15), "E4C294")
    box("Blue hall", (0,4.21,2.4), (10,.25,6), "182953")
    for x in (-2.4,-1.2,0,1.2,2.4):
        box("Window", (x,4.06,2.7), (1.13,.07,3.54), "6AB3F5", .02, glow=1.5)
        box("Crossbar", (x,4.01,2.8), (1.14,.08,.07), "2B4763")
    pivot = node("Door hinge", (-1.145,.04,0))
    box("Crimson door", (1.145,0,2.168), (2.286,.145,4.326), "911932", .027, pivot)
    for x in (.608,1.682):
        for z,h in ((1.24,2.07),(3.86,.52)):
            box("Raised panel", (x,-.09,z), (.92,.083,h), "B92437", .04, pivot)
            box("Panel inset", (x,-.14,z), (.775,.053,h-.14), "911932", .023, pivot)
    box("Brass handle", (2.05,-.225,1.5), (.185,.22,.33), "FFC65B", .08, pivot)
    box("Counter rim", (1.145,-.101,3), (1.595,.16,.99), "F09246", .064, pivot)
    box("Counter", (1.145,-.185,3), (1.505,.045,.91), "180F1C", .02, pivot)
    for digit in (1,0):
        font = bpy.data.curves.new("Digit", "FONT")
        font.body = str(digit)
        font.align_x = font.align_y = 'CENTER'
        font.size = 1.07
        font.extrude = .008
        font.bevel_depth = .012
        font.materials.append(material("FF1541" if not digit else "FFBB47", 4))
        obj = node("Readout " + str(digit), (1.145,-.218,3.01), pivot, font)
        obj.rotation_euler.x = rad(90)
        animate(obj, "scale", [(1,(digit,)*3), (22,(digit,)*3), (23,(1-digit,)*3)])
    turn(pivot, [(1,(0,0,0)),(34,(0,0,0)),(38,(0,0,3)),(59,(0,0,93)),(67,(0,0,90))])


def camera_shot(frame, name, start, end, lens, last):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    cam = node(name,start[0],data=data)
    for key, (position, target) in ((frame,start),(last,end)):
        cam.location = position
        cam.rotation_euler = (Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler()
        for prop in ("location","rotation_euler"):
            cam.keyframe_insert(data_path=prop, frame=key)
    scene.timeline_markers.new(name,frame=frame).camera = cam
    if frame == 1:
        scene.camera = cam


def build():
    hallway()
    hero, body, head, arms = actor("Mia", (-.49,-1.32,0), RED_HOODIE)
    twin, spine, face, hands = actor("Visitor", (.27,1.0,0), WHITE_HOODIE, True)
    turn(hero, [(1,(0,0,5)),(27,(0,0,5)),(47,(0,0,49)),(62,(0,0,72))])
    turn(body, [(1,(0,0,0)),(20,(0,0,0)),(28,(-6,-6,9)),(50,(-3,0,18))])
    turn(head, [(1,(0,0,-5)), (18,(0,3,3)), (31,(10,-4,40)), (49,(5,2,51)),(64,(0,1,52))])
    for i, arm in enumerate(arms):
        side = 1 if i else -1
        turn(arm, [(1,(4,side*-6,0)),(22,(4,side*-6,0)),
                   (34,(-43+i*21,side*-22,0)),(60,(-10,side*-8,0))])
    turn(spine, [(45,(0,0,0)), (70,(3,1,-6)), (96,(6,0,-3))])
    turn(face, [(42,(8,0,-3)),(71,(0,0,1)),(85,(-2,14,0)),(96,(-3,12,0))])
    turn(hands[1], [(62,(0,-5,0)),(77,(-23,-139,0)),(83,(-24,-112,0)),
                   (89,(-21,-145,0)),(96,(-24,-117,0))])
    light("Softbox", (-3,-4.7,4.7), (1,.68,.44), 420, 3.2, (0,-.5,2))
    light("Fill", (3,-4,3.3), (.53,.73,1), 300, 3, (0,-.5,2.1))
    light("Moon", (1,2.6,3.9), (.24,.65,1), 520, 2.4, (0,0,1.7))
    signal = light("Alarm", (.45,-.66,3.45), (1,.032,.02), 0, .48)
    animate(signal.data, "energy", [(1,3),(22,3),(24,94),(33,33),(40,53),(59,0)])
    camera_shot(1, "One left", ((.12,-6.23,4.24),(-.24,-.5,2.13)),
                ((.04,-5.81,4.22),(-.26,-.6,2.27)), 40, 18)
    camera_shot(19, "Countdown", ((.12,-1.82,3.77),(0,-.21,3)),
                ((.05,-1.35,3.39),(0,-.21,3)), 30, 32)
    camera_shot(33, "Behind you", ((1.42,-6.08,3.57),(-.04,-.2,2.06)),
                ((1.13,-5.89,3.23),(-.01,0,2.09)), 43, 65)
    camera_shot(66, "The visitor", ((1.29,-3.75,2.58),(.48,.92,2.03)),
                ((.78,-2.61,2.46),(.41,.88,2.2)), 37, LAST_FRAME)
    scene.frame_set(1)


if __name__ == "__main__":
    build()
