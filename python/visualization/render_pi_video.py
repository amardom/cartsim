"""VTK 3D comparison of exported runs; cosmetic transparency never changes physics."""
import argparse,csv,hashlib,json,math,subprocess
from functools import lru_cache
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from validate_demo import read

W,H=1920,1080
RH=540
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
COLORS={'ink':'#eef3fa','muted':'#91a7bb','blue':'#6ca9cb','red':'#ed795e','gold':'#ffd382'}

@lru_cache(maxsize=32)
def font(size,bold=False):return ImageFont.truetype(BOLD if bold else FONT,size)

def load(run):
    meta=dict(line.split('=',1) for line in (run/'run.txt').read_text().splitlines())
    with (run/'counts.csv').open() as stream:counts=list(csv.DictReader(stream))
    frames=ET.parse(run/'cells.pvd').findall('./Collection/DataSet')
    data=[]
    for frame in frames:
        time=float(frame.attrib['timestep']);xyz,arrays=read(run/frame.attrib['file'])
        row=counts[round(time/float(meta['dt_min']))]
        if abs(float(row['time_min'])-time)>1e-9:raise ValueError('Frame time mismatch')
        tumor=arrays['cell_type']==0
        if int(row['alive'])!=sum(tumor&(arrays['cell_state']==0)) or int(row['dead'])!=sum(tumor&(arrays['cell_state']==1)):
            raise ValueError('Frame counts mismatch')
        data.append((time,xyz,arrays,row))
    return meta,data,counts

class Scene:
    def __init__(self,renderer):
        self.renderer=renderer
        renderer.SetBackground(.018,.031,.048)
        renderer.SetBackground2(.045,.070,.095);renderer.GradientBackgroundOn()
        renderer.SetUseFXAA(True);renderer.SetUseDepthPeeling(True)
        renderer.SetMaximumNumberOfPeels(6);renderer.SetOcclusionRatio(.08)
        renderer.AutomaticLightCreationOff()
        for position,color,intensity in [((70,-70,130),(1.,.91,.80),1.5),
                ((-100,60,60),(.54,.76,1.),1.2),((-30,-90,-10),(.55,.83,1.),.9)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*position)
            light.SetFocalPoint(0,0,0);light.SetColor(*color);light.SetIntensity(intensity);renderer.AddLight(light)
        self.source=vtk.vtkSphereSource();self.source.SetRadius(1)
        self.source.SetThetaResolution(28);self.source.SetPhiResolution(20)
        self.groups=[]
        for color,opacity,roughness in [((.29,.53,.70),1.,.37),((.40,.65,.81),.14,.48),
                ((.94,.30,.20),.96,.42),((1.,.72,.28),1.,.25)]:
            poly=vtk.vtkPolyData();mapper=vtk.vtkGlyph3DMapper()
            mapper.SetInputData(poly);mapper.SetSourceConnection(self.source.GetOutputPort())
            mapper.SetScaleArray('radius');mapper.SetScaleModeToScaleByMagnitude();mapper.ScalarVisibilityOff()
            actor=vtk.vtkActor();actor.SetMapper(mapper)
            prop=actor.GetProperty();prop.SetColor(*color);prop.SetOpacity(opacity)
            prop.SetInterpolationToPBR();prop.SetMetallic(.08);prop.SetRoughness(roughness)
            renderer.AddActor(actor);self.groups.append(poly)
        self.trails=vtk.vtkPolyData();mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(self.trails)
        actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(1.,.73,.32)
        actor.GetProperty().SetOpacity(.35);actor.GetProperty().SetLineWidth(1.5);renderer.AddActor(actor)
        wire=vtk.vtkSphereSource();wire.SetRadius(50);wire.SetThetaResolution(20);wire.SetPhiResolution(12)
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(wire.GetOutputPort())
        actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetRepresentationToWireframe()
        actor.GetProperty().SetColor(.3,.52,.66);actor.GetProperty().SetOpacity(.055);renderer.AddActor(actor)
        camera=renderer.GetActiveCamera();camera.ParallelProjectionOn();camera.SetParallelScale(69)
        self.front=np.array([math.cos(.43)*math.cos(.70),math.cos(.43)*math.sin(.70),math.sin(.43)])

    def update(self,data,index):
        _,xyz,a,_=data[index];tumor=a['cell_type']==0;alive=tumor&(a['cell_state']==0)
        dead=tumor&(a['cell_state']==1);cart=a['cell_type']==1
        visible=np.linalg.norm(xyz,axis=1)<=65
        front=xyz@self.front>0
        masks=[alive&~front,alive&front,dead,cart&visible]
        for poly,mask in zip(self.groups,masks):
            points=vtk.vtkPoints();points.SetData(numpy_to_vtk(xyz[mask],deep=True));poly.SetPoints(points)
            radius=numpy_to_vtk(a['radius_um'][mask],deep=True);radius.SetName('radius');poly.GetPointData().AddArray(radius)
            poly.Modified()
        points=vtk.vtkPoints();lines=vtk.vtkCellArray()
        histories={int(i):[] for i in a['cell_id'][cart]}
        for _,p,values,_ in data[max(0,index-20):index+1]:
            for ident,pos in zip(values['cell_id'][values['cell_type']==1],p[values['cell_type']==1]):
                histories[int(ident)].append(pos)
        for history in histories.values():
            tail=[]
            for p in history:
                if np.linalg.norm(p)>65:tail=[]
                else:tail.append(p)
            if len(tail)<2:continue
            ids=[]
            for p in tail:ids.append(points.InsertNextPoint(*p))
            lines.InsertNextCell(len(ids))
            for ident in ids:lines.InsertCellPoint(ident)
        self.trails.SetPoints(points);self.trails.SetLines(lines);self.trails.Modified()
        phase=index/max(1,len(data)-1)
        az=.70+.24*phase;el=.43+.035*math.sin(math.pi*phase)
        camera=self.renderer.GetActiveCamera()
        camera.SetPosition(240*math.cos(el)*math.cos(az),240*math.cos(el)*math.sin(az),240*math.sin(el))
        camera.SetFocalPoint(0,0,0);camera.SetViewUp(0,0,1);self.renderer.ResetCameraClippingRange()
        return int(np.sum(cart&~visible))

def base_image():
    # Editorial overlay is separate from the physical VTK scene.
    im=Image.new('RGB',(W,H),'#08131e');draw=ImageDraw.Draw(im)
    draw.text((58,25),'CAR-T | ATAQUE Y APERTURA DE ESPACIO',font=font(38,True),fill=COLORS['ink'])
    draw.text((60,78),'Caso simulado emparejado  ·  ataque 4/min  ·  30 minutos simulados',font=font(21),fill=COLORS['muted'])
    for x,color,label in [(1210,COLORS['blue'],'Tumor vivo'),(1460,COLORS['red'],'Restos'),(1660,COLORS['gold'],'CAR-T')]:
        draw.ellipse((x,85,x+12,97),fill=color)
        draw.text((x+23,78),label,font=font(18),fill=COLORS['muted'])
    draw.line((58,123,1862,123),fill='#294152',width=1)
    for x,title,subtitle,color in [(60,'RETIRADA INMEDIATA','Referencia límite: volumen liberado al morir',COLORS['blue']),
            (1016,'RESTOS PERSISTENTES','2 min de retención + 4 min de contracción de volumen',COLORS['red'])]:
        draw.rectangle((x,144,x+5,191),fill=color)
        draw.text((x+18,137),title,font=font(25,True),fill=COLORS['ink'])
        draw.text((x+18,174),subtitle,font=font(16),fill=COLORS['muted'])
    return im

def compose(scene,index,data,outside,counts):
    im=base_image();im.paste(scene,(0,206));draw=ImageDraw.Draw(im)
    t=data[0][index][0]
    for panel in (0,1):
        x=60+956*panel;row=data[panel][index][3]
        draw.rounded_rectangle((x,752,x+805,834),radius=14,fill='#0c1b28',outline='#294152')
        draw.text((x+18,762),f"Vivas {int(row['alive']):3d}     Muertas presentes {int(row['dead']):2d}     Retiradas {int(row['removed']):2d}",font=font(20,True),fill=COLORS['ink'])
        draw.text((x+18,798),f"Vista central R=65 µm  ·  CAR-T fuera: {outside[panel]}/24",font=font(16),fill=COLORS['muted'])
        length=20*RH/138
        draw.line((x+28,704,x+28+length,704),fill='#b5c6d5',width=3)
        draw.text((x+28,674),'20 µm',font=font(16),fill=COLORS['muted'])
    draw.rounded_rectangle((845,213,1075,258),radius=12,fill='#091521',outline='#294152')
    label=f'{t:05.2f} min';box=draw.textbbox((0,0),label,font=font(24,True))
    draw.text(((W-(box[2]-box[0]))/2,220),label,font=font(24,True),fill=COLORS['ink'])
    # Exact whole-run cumulative deaths, including CAR-T outside the viewing radius.
    x0,y0,cw,ch=74,884,740,110
    ymax=max(1,max(389-int(r['alive']) for group in counts for r in group))
    draw.text((x0,y0-27),'MUERTES TUMORALES ACUMULADAS · CASO INDIVIDUAL',font=font(14,True),fill=COLORS['muted'])
    draw.line((x0,y0+ch,x0+cw,y0+ch),fill='#294152',width=1)
    for group,color in zip(data,(COLORS['blue'],COLORS['red'])):
        points=[(x0+f[0]/30*cw,y0+ch-(389-int(f[3]['alive']))/ymax*ch) for f in group[:index+1]]
        if len(points)>1:draw.line(points,fill=color,width=3)
    draw.text((x0+cw+12,y0+ch-12),'30 min',font=font(14),fill=COLORS['muted'])
    draw.text((1008,859),'RESULTADO DE CAMPAÑA · 16 REALIZACIONES',font=font(15,True),fill=COLORS['muted'])
    draw.text((1008,891),'Beneficio de acelerar el ataque de 1 a 4/min',font=font(20),fill=COLORS['ink'])
    draw.text((1008,924),'26,94',font=font(34,True),fill=COLORS['blue'])
    draw.text((1138,937),'vs',font=font(19),fill=COLORS['muted'])
    draw.text((1180,924),'6,94',font=font(34,True),fill=COLORS['red'])
    draw.text((1300,937),'muertes adicionales medias',font=font(17),fill=COLORS['ink'])
    draw.text((1008,973),'IC 95% exploratorio: [20,31; 33,69] vs [5,44; 8,63]',font=font(14),fill=COLORS['muted'])
    draw.text((1008,997),'Retirada inmediata vs completa en 6 min. Contraste a 30 min.',font=font(13),fill=COLORS['muted'])
    draw.line((58,1021,1862,1021),fill='#294152',width=1)
    draw.text((60,1035),'Geometría sintética · Frente semitransparente solo en el render · Sin calibración biológica',font=font(17),fill=COLORS['muted'])
    return im

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('immediate',type=Path);parser.add_argument('retained',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--preview',action='store_true');args=parser.parse_args()
    if args.output.exists():raise ValueError('Output exists')
    loaded=[load(args.immediate),load(args.retained)]
    meta=[x[0] for x in loaded];data=[x[1] for x in loaded];counts=[x[2] for x in loaded]
    if [f[0] for f in data[0]]!=[f[0] for f in data[1]]:raise ValueError('Unmatched frames')
    for key in ('seed','geometry_seed','dt_min','duration_min','attack_rate_per_min','detach_rate_per_min','recognition'):
        if meta[0][key]!=meta[1][key]:raise ValueError('Unmatched '+key)
    if (args.immediate/'initial_tumor.vtp').read_bytes()!=(args.retained/'initial_tumor.vtp').read_bytes():raise ValueError('Geometry changed')
    window=vtk.vtkRenderWindow();window.SetOffScreenRendering(1);window.SetSize(W,RH)
    window.SetMultiSamples(0);window.SetAlphaBitPlanes(1)
    scenes=[]
    for panel in (0,1):
        renderer=vtk.vtkRenderer();renderer.SetViewport(panel/2,0,(panel+1)/2,1);window.AddRenderer(renderer)
        scenes.append(Scene(renderer))
    capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.SetInputBufferTypeToRGB();capture.ReadFrontBufferOff();capture.ShouldRerenderOff()
    if args.preview:indices=[len(data[0])//2]
    else:indices=list(range(len(data[0])))
    fps=24
    encoder=None
    if not args.preview:
        encoder=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
            '-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(args.output)],stdin=subprocess.PIPE)
    for n,index in enumerate(indices):
        outside=[scene.update(values,index) for scene,values in zip(scenes,data)]
        window.Render();capture.Modified();capture.Update()
        rgb=vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars()).reshape(RH,W,3)[::-1].copy()
        frame=compose(Image.fromarray(rgb),index,data,outside,counts)
        if args.preview:frame.save(args.output)
        else:
            # Hold endpoint cards; intermediate frames are genuine exported states.
            repetitions=36 if index in (0,len(data[0])-1) else 1
            for _ in range(repetitions):encoder.stdin.write(frame.tobytes())
            if index==len(data[0])//2:frame.save(args.output.with_suffix('.png'))
        if n%60==0:print(f'Rendered {n+1}/{len(indices)}',flush=True)
    if encoder:
        encoder.stdin.close()
        if encoder.wait()!=0:raise RuntimeError('Video encoding failed')
        manifest=dict(vtk_version=vtk.vtkVersion.GetVTKVersion(),resolution=[W,H],fps=fps,exported_frames=len(data[0]),
            frame_count=len(data[0])+70,renderer='True sphere glyphs / PBR / three lights / depth peeling / FXAA / parallel slow-orbit camera',
            source_runs=[str(args.immediate),str(args.retained)],seed=meta[0]['seed'],geometry_seed=meta[0]['geometry_seed'],
            camera_view='Spherical center radius 65um; outside CAR-T counted explicitly; whole-run metrics retained',
            transparency='Fixed frontal hemisphere of living cells opacity .14; render-only, no collision modification',
            cohort_summary='Stored central campaign: immediate gain 26.9375 vs retained6min 6.9375; n16; one absolute arm numerical target outside tolerance',
            video_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),calibrated=False)
        args.output.with_suffix('.json').write_text(json.dumps(manifest,indent=2)+'\n')
    window.Finalize()

if __name__=='__main__':main()
