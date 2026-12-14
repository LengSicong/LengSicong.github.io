"""Full scale badminton racquet, in mm. The centre of the bed is the origin."""
from math import cos, pi, sin, tau


class _Surface:
    """Join rings in a single mesh, keeping paint boundaries on shared vertices."""
    def __init__(self):
        self.verts, self.faces, self.paints, self.palette = [], [], [], []

    def sweep(self, rings, paint, closed=False):
        base, n = len(self.verts), len(rings[0])
        for ring in rings:
            self.verts.extend(ring)
        for i in range(len(rings) if closed else len(rings)-1):
            a = base + n*i
            b = base + n*((i+1) % len(rings))
            for j in range(n):
                k = (j+1) % n
                self.faces.append((a+j, a+k, b+k, b+j))
                mat = paint(i,j) if callable(paint) else paint
                if mat not in self.palette:
                    self.palette.append(mat)
                self.paints.append(self.palette.index(mat))

    def build(self, r, name):
        ob = r.mesh(self.verts, self.faces, self.palette[0])
        ob.name = name
        for mat in self.palette[1:]:
            ob.data.materials.append(mat)
        if len(self.palette) > 1:
            ob.data.polygons.foreach_set('material_index', self.paints)


def _rim(t):
    """Slightly squared crown. Return the centre line and its outward normal."""
    c, s = cos(t), sin(t)
    f = 1 + .114*c*c + .034*c
    x, z = 117.7*c, 93*s*f
    nx, nz = 93*(c*f - s*s*(.228*c+.034)), 117.7*s
    length = (nx*nx+nz*nz)**.5
    return x, z, nx/length, nz/length


def _hoop(r, carbon, enamel):
    rim = _Surface()
    # A recessed channel along the outside protects the return runs. The
    # shoulders at either edge of it carry a glint all the way round the hoop.
    profile = [(3.86,0), (3.94,1.08), (4.6,1.62), (4.8,2.12),
               (4.61,2.83), (3.96,3.78), (2.88,4.6), (1.32,5.16),
               (-.44,5.32), (-2.05,4.98), (-3.32,4.24), (-4.08,3.3),
               (-4.55,2.2), (-4.76,1.05), (-4.8,0)]
    profile += [(d,-y) for d,y in profile[-2:0:-1]]
    # Extra stations at the decal edges give crisp, swept-back painted bands
    # without separate overlays or z-fighting, even at grazing camera angles.
    bands = [(0, carbon), (11, r.gold), (12, r.green), (35, enamel),
             (40, carbon), (42, enamel), (43, carbon), (47, enamel),
             (49, carbon), (95, r.gold), (96, r.moss), (113, r.green),
             (128, enamel), (130, carbon), (154, r.green), (166, carbon)]
    stops = sorted(set(range(0,180,2)) | {d for d,_ in bands})
    degrees = stops + [360-d for d in reversed(stops) if d]
    rings = []
    for deg in degrees:
        t = deg*pi/180
        ring = []
        for d,y in profile:
            x,z,nx,nz = _rim(t + .022*d*sin(t))
            ring.append((x+d*nx, y, z+d*nz))
        rings.append(ring)

    def paint(i,j):
        distance = min(degrees[i], 360-degrees[i+1] if i+1 < len(degrees) else 0)
        panel = next(mat for start,mat in reversed(bands) if distance >= start)
        edge = min(j,len(profile)-1-j)
        if edge < 2:
            return r.dark
        if edge == 3 and 49 <= distance < 95:
            return r.green
        if edge >= 11:
            return r.graphite if edge < 13 else r.dark
        return panel

    rim.sweep(rings, paint, True)
    rim.build(r, 'Racquet · aero frame')


def _hole(axis, value, end):
    """Solve for a string end on the inside lip of the frame."""
    lo, hi = (0, pi) if axis == 0 else (-pi/2, pi/2)
    for _ in range(20):
        t = (lo + hi)/2
        x,z,nx,nz = _rim(t)
        before = x-4.8*nx > value if axis == 0 else z-4.8*nz < value
        if before:
            lo = t
        else:
            hi = t
    if end < 0:
        t = -t if axis == 0 else pi-t
    return t % tau


def _bed(r):
    cord = r.finish('Braided flax', 'a6a586', .08, .42)
    cross = r.finish('Braided flax cross', '989b79', .07, .42)
    bed, eyelets = _Surface(), _Surface()
    circle = [(cos(tau*i/8),sin(tau*i/8)) for i in range(8)]
    # Each station along a main passes alternately above and below the crosses.
    # Crosses have the opposite phase. Keep the last few mm free to turn into
    # the grommets, several of which share a very tight corner.
    mains = [(i-10.5)*7.55 for i in range(22)]
    crosses = [(j-11)*8.65 for j in range(23)]
    ends = {}
    for axis,grid in enumerate((crosses,mains)):
        for i,p in enumerate(grid):
            for sign in (-1,1):
                ends[axis,i,sign] = _hole(axis,p,sign)
    keys = sorted(ends, key=ends.get)
    for a,b in zip(keys,keys[1:]):
        gap = ends[b]-ends[a]
        if gap < .035:
            ends[a] -= (.035-gap)/2
            ends[b] += (.035-gap)/2

    def anchor(key):
        x,z,nx,nz = _rim(ends[key])
        return x-5.5*nx, 0, z-5.5*nz

    for axis,grid in enumerate((crosses,mains)):
        other = crosses if axis else mains
        for i,p in enumerate(grid):
            start,end = [anchor((axis,i,sign)) for sign in (-1,1)]
            direction = 0 if axis else 2
            nodes = [start]
            for j,q in enumerate(other):
                for step in range(3 if j < len(other)-1 else 1):
                    u = q + step*(other[1]-other[0])/3
                    if start[direction]+1.6 < u < end[direction]-1.6:
                        y = .38*(-1)**(i+j+axis)*cos(step*pi/3)
                        nodes.append((u,y,p) if axis else (p,y,u))
            nodes.append(end)
            rings = [[(x if axis else x-.37*s, y+.37*c, z+.37*s if axis else z)
                      for c,s in circle] for x,y,z in nodes]
            bed.sweep(rings, cord if axis else cross)

    # Flared polymer eyelets, with the cord continuing along the outer channel
    # to the next eyelet. Alternate pairs leave space for the throat.
    for key in keys:
        x,z,nx,nz = _rim(ends[key])
        profile = [(-5.42,.32),(-5.54,.53),(-5.43,.97),(-5.15,1.15),
                   (-4.34,1.05),(3.5,1.1),(3.98,1.21),(4.35,1.02),
                   (4.46,.57),(4.19,.32)]
        eyelets.sweep([[(x+d*nx-rad*s*nz, rad*c, z+d*nz+rad*s*nx)
                        for c,s in circle] for d,rad in profile], r.dark)
    for a,b in zip(keys[::2],keys[1::2]):
        # Route across the crown, but never across the socket on the shaft.
        if ends[a] < pi < ends[b]:
            continue
        rings = []
        for j in range(9):
            x,z,nx,nz = _rim(ends[a]+(ends[b]-ends[a])*j/8)
            d = 4.28 if 0 < j < 8 else 4.02
            rings.append([(x+(d+.35*c)*nx,.35*s,z+(d+.35*c)*nz) for c,s in circle])
        bed.sweep(rings, cord)
    bed.build(r, 'Racquet · woven bed')
    eyelets.build(r, 'Racquet · grommets')


def _shaft(r, carbon, enamel):
    shaft = _Surface()
    # The shaft, cone and reinforced T joint share a single continuous skin.
    def turn(profile, n=32):
        rings = [[(x,h*cos(tau*i/n),d*sin(tau*i/n)) for i in range(n)]
                 for x,h,d,_ in profile]
        shaft.sweep(rings, lambda i,j: profile[i][-1])

    turn([(-540,.02,.02,r.dark),(-540,14,14,r.dark),(-539,16,16,r.dark),
          (-537,16.3,16.3,r.moss),(-535,16.3,16.3,r.gold),(-534,16,16,r.dark),
          (-525,13.35,13.35,r.rubber),(-374,12.8,12.8,carbon),
          (-370,13.86,13.86,carbon),(-365,13.86,13.86,r.gold),
          (-364,13.64,13.64,r.green),(-355,10.1,10.1,carbon),
          (-344,6.7,6.7,carbon),(-338,5.35,5.35,carbon),
          (-334,5.05,5.05,r.gold),(-332,5.05,5.05,carbon),
          (-331,4.45,4.45,carbon),(-330,3.55,3.55,carbon),
          (-316,3.51,3.51,enamel),(-314,3.5,3.5,carbon),
          (-311,3.5,3.5,enamel),(-270,3.4,3.4,r.green),
          (-263,3.4,3.4,carbon),(-183,3.34,3.34,r.gold),
          (-182,3.34,3.34,carbon),(-161,3.36,3.36,r.moss),
          (-148,3.49,3.49,r.green),(-144,3.6,3.6,carbon),
          (-139,3.9,4.1,carbon),(-131,4.5,5.5,carbon),
          (-126,4.95,7.8,carbon),(-122,5.05,12.2,carbon),(-118,4.44,18.5,carbon)])
    # Spiral overgrip. The small lip at each overlap catches the softbox.
    # Shift the radial profile by one sample per angle, so each full turn
    # meets the next with no seam running down the length of the grip.
    n = 32
    overlap = [-.21,.16,.28,.24,.18] + [.1]*(n-5)
    rings = []
    for i in range(11*n+1):
        x = -534 + 164*i/(11*n)
        ring = []
        for j in range(n):
            t = j*tau/n
            phase = (i-j)%n
            lip = overlap[phase]
            rad = (13.35+lip+1.63*max(0,(-x-514)/20))/cos((t+pi/8)%(pi/4)-pi/8)
            ring.append((x,rad*cos(t),rad*sin(t)))
        rings.append(ring)
    shaft.sweep(rings, lambda i,j: r.dark if (i-j)%n < 2 else r.rubber)
    shaft.build(r, 'Racquet · shaft and grip')


def make(r):
    """Register all rigid parts under the caller's active assembly."""
    carbon = r.finish('Satin carbon', '2d3432', .54, .29)
    enamel = r.finish('Parchment lacquer', 'efe5c7', .17, .29)
    _hoop(r, carbon, enamel)
    _bed(r)
    _shaft(r, carbon, enamel)
