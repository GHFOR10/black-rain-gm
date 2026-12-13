package com.ghfor10.blackraingm;
import android.app.Activity;import android.content.pm.ActivityInfo;import android.graphics.*;
import android.media.*;import android.opengl.*;import android.os.Bundle;import android.view.*;
import javax.microedition.khronos.egl.EGLConfig;import javax.microedition.khronos.opengles.GL10;
import java.nio.*;import java.util.*;

public class MainActivity extends Activity{
 GameView gv; Overlay ov; SoundPool sp; int sGun,sReload,sGroan,sHit,sThunder,sRain,sHurt,rainId;
 protected void onCreate(Bundle b){super.onCreate(b);
  setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_LANDSCAPE);
  getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
  FrameLayoutFix root=new FrameLayoutFix(this);
  gv=new GameView(this); ov=new Overlay(this);
  root.addView(gv); root.addView(ov); setContentView(root); hideBars();
  AudioAttributes aa=new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).build();
  sp=new SoundPool.Builder().setMaxStreams(10).setAudioAttributes(aa).build();
  sGun=sp.load(this,R.raw.gun,1);sReload=sp.load(this,R.raw.reload,1);sGroan=sp.load(this,R.raw.groan,1);
  sHit=sp.load(this,R.raw.hit,1);sThunder=sp.load(this,R.raw.thunder,1);sRain=sp.load(this,R.raw.rain,1);sHurt=sp.load(this,R.raw.hurt,1);
 }
 static class FrameLayoutFix extends android.widget.FrameLayout{FrameLayoutFix(android.content.Context c){super(c);}}
 void hideBars(){getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);}
 public void onWindowFocusChanged(boolean f){super.onWindowFocusChanged(f);if(f)hideBars();}
 protected void onPause(){super.onPause();gv.onPause();if(sp!=null&&rainId!=0)sp.pause(rainId);}
 protected void onResume(){super.onResume();gv.onResume();hideBars();}
 void play(int id,float v){if(sp!=null)sp.play(id,v,v,1,0,1f);}
 void startRain(){if(rainId==0)rainId=sp.play(sRain,.5f,.5f,0,-1,1f);else sp.resume(rainId);}

 // ---------- shared state ----------
 static volatile float joyX,joyY; static volatile boolean firing;
 Game game=new Game();
 class Game{
  float px=0,pz=6,yaw=0,pitch=0,hp=100;int ammo=12,mag=12,med=3,score=0,wave=1,kills=0;
  boolean started=false,over=false;float reloadT=0,fireCd=0,flash=0,hurtT=0,shake=0;
  volatile float bloodX,bloodZ,bloodT=0;volatile boolean bloodHead;
  ArrayList<Z> zs=new ArrayList<Z>();int toSpawn=6;float spawnT=0,lightning=0,lightT=4;
  Random rnd=new Random(42);
  class Z{float x,z,hp=60,sp,ph,atk=0;boolean dead=false;float fall=0;}
  void reset(){px=0;pz=6;yaw=0;pitch=0;hp=100;ammo=12;med=3;score=0;wave=1;kills=0;zs.clear();toSpawn=6;over=false;started=true;}
  void shoot(){
   if(ammo<=0||reloadT>0)return;ammo--;flash=1;shake=.12f;play(sGun,1f);
   float dx=(float)(-Math.sin(yaw)*Math.cos(pitch)),dz=(float)(-Math.cos(yaw)*Math.cos(pitch)),dy=(float)Math.sin(pitch);
   Z best=null;float bd=1e9f;
   for(Z z:zs){if(z.dead)continue;float vx=z.x-px,vz=z.z-pz;float d=vx*vx+vz*vz;if(d>900)continue;
    float t=vx*dx+vz*dz;if(t<0)continue;float cx=px+dx*t,cz=pz+dz*t,cy=1.6f+dy*t;
    float dd=(z.x-cx)*(z.x-cx)+(z.z-cz)*(z.z-cz);float head=(cy-1.62f)*(cy-1.62f);
    if(dd<.22f&&cy>.2f&&cy<2.0f&&d<bd){bd=d;best=z;bestHead=head<.06f;}}
   if(best!=null){bloodX=best.x;bloodZ=best.z;bloodT=1;bloodHead=bestHead;best.hp-=bestHead?120:34;score+=bestHead?150:50;play(sHit,.8f);
    if(best.hp<=0&&!best.dead){best.dead=true;kills++;score+=200;play(sGroan,.9f);}}
   if(ammo==0)reload();
  }
  boolean bestHead;
  void reload(){if(reloadT<=0&&ammo<mag){reloadT=1.4f;play(sReload,.9f);}}
  void heal(){if(med>0&&hp<100){med--;hp=Math.min(100,hp+45);}}
  void update(float dt){
   if(!started||over)return;
   float sp2=4.2f;float fx=(float)-Math.sin(yaw),fz=(float)-Math.cos(yaw),rx=(float)Math.cos(yaw),rz=(float)-Math.sin(yaw);
   px+=(fx*-joyY+rx*joyX)*sp2*dt;pz+=(fz*-joyY+rz*joyX)*sp2*dt;
   px=Math.max(-5.5f,Math.min(5.5f,px));pz=Math.max(-38,Math.min(10,pz));
   fireCd-=dt;if(firing&&fireCd<=0){shoot();fireCd=.16f;}
   if(reloadT>0){reloadT-=dt;if(reloadT<=0)ammo=mag;}
   flash=Math.max(0,flash-dt*9);hurtT=Math.max(0,hurtT-dt*2);shake=Math.max(0,shake-dt);
   lightT-=dt;if(lightT<0){lightning=1;lightT=5+rnd.nextFloat()*8;play(sThunder,.7f);}
   lightning=Math.max(0,lightning-dt*5);
   spawnT-=dt;
   if(toSpawn>0&&spawnT<=0&&zs.size()<14){Z z=new Z();z.x=-5+rnd.nextFloat()*10;z.z=pz-26-rnd.nextFloat()*10;z.hp=55+wave*12;z.sp=.9f+rnd.nextFloat()*.7f+wave*.05f;z.ph=rnd.nextFloat()*6;zs.add(z);toSpawn--;spawnT=.9f;}
   boolean alive=false;
   for(Z z:zs){if(z.dead){z.fall=Math.min(1,z.fall+dt*2);continue;}alive=true;
    float vx=px-z.x,vz=pz-z.z,d=(float)Math.sqrt(vx*vx+vz*vz);
    if(d>1.5f){z.x+=vx/d*z.sp*dt;z.z+=vz/d*z.sp*dt;z.ph+=dt*5;}
    else{z.atk-=dt;if(z.atk<=0){z.atk=1;hp-=9;hurtT=1;shake=.2f;play(sHurt,.9f);if(hp<=0){hp=0;over=true;}}}
   }
   if(toSpawn==0&&!alive){wave++;toSpawn=5+wave*2;med++;score+=500;}
   if(rnd.nextFloat()<dt*.15f)play(sGroan,.35f);
  }
 }

 // ---------- overlay / HUD / touch ----------
 class Overlay extends View{
  Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);int joyId=-1,aimId=-1,fireId=-1;float jcx,jcy,lastX,lastY;
  Overlay(android.content.Context c){super(c);}
  String fa(Object o){String s=String.valueOf(o);String d="۰۱۲۳۴۵۶۷۸۹";StringBuilder b=new StringBuilder();
   for(char ch:s.toCharArray())b.append(ch>='0'&&ch<='9'?d.charAt(ch-'0'):ch);return b.toString();}
  void btn(Canvas c,float x,float y,float r,String t,int col){p.setColor(col);p.setAlpha(150);c.drawCircle(x,y,r,p);
   p.setAlpha(255);p.setColor(Color.WHITE);p.setTextAlign(Paint.Align.CENTER);p.setTextSize(r*.52f);
   c.drawText(t,x,y+r*.18f,p);}
  protected void onDraw(Canvas c){int W=getWidth(),H=getHeight();Game g=game;
   if(g.hurtT>0){p.setColor(Color.RED);p.setAlpha((int)(90*g.hurtT));c.drawRect(0,0,W,H,p);p.setAlpha(255);}
   if(!g.started||g.over){p.setColor(Color.argb(170,5,5,18));c.drawRect(0,0,W,H,p);
    p.setTextAlign(Paint.Align.CENTER);p.setColor(Color.rgb(255,90,60));p.setTextSize(H*.13f);
    c.drawText(g.over?"پایان بازی":"باران سیاه",W/2f,H*.34f,p);
    p.setColor(Color.WHITE);p.setTextSize(H*.055f);
    c.drawText(g.over?("امتیاز تو: "+fa(g.score)+"   موج: "+fa(g.wave)):"زامبی‌ها میان... زنده بمون!",W/2f,H*.47f,p);
    p.setColor(Color.rgb(200,30,30));c.drawRoundRect(W/2f-H*.28f,H*.56f,W/2f+H*.28f,H*.72f,40,40,p);
    p.setColor(Color.WHITE);p.setTextSize(H*.07f);c.drawText(g.over?"دوباره بازی":"شروع بازی",W/2f,H*.665f,p);
    postInvalidateDelayed(50);return;}
   // HUD
   p.setTextAlign(Paint.Align.RIGHT);p.setColor(Color.WHITE);p.setTextSize(H*.055f);
   c.drawText("موج "+fa(g.wave)+"    امتیاز "+fa(g.score),W-24,H*.08f,p);
   p.setTextAlign(Paint.Align.LEFT);
   c.drawText("جان",24,H*.08f,p);
   p.setColor(Color.argb(160,60,60,60));c.drawRoundRect(24,H*.1f,W*.3f,H*.145f,12,12,p);
   p.setColor(g.hp>35?Color.rgb(60,220,90):Color.RED);c.drawRoundRect(24,H*.1f,24+(W*.3f-24)*g.hp/100f,H*.145f,12,12,p);
   p.setColor(Color.WHITE);p.setTextSize(H*.05f);
   c.drawText("تیر "+fa(g.ammo)+"/"+fa(g.mag)+(g.reloadT>0?"  در حال خشاب‌گذاری...":"")+"   درمان ✚"+fa(g.med),24,H*.21f,p);
   // crosshair
   p.setColor(Color.WHITE);p.setStrokeWidth(3);float cx=W/2f,cy=H/2f;
   c.drawLine(cx-22,cy,cx-7,cy,p);c.drawLine(cx+7,cy,cx+22,cy,p);c.drawLine(cx,cy-22,cx,cy-7,p);c.drawLine(cx,cy+7,cx,cy+22,p);
   p.setColor(Color.RED);c.drawCircle(cx,cy,3,p);
   // joystick base
   jcx=H*.22f;jcy=H*.76f;p.setColor(Color.WHITE);p.setAlpha(60);c.drawCircle(jcx,jcy,H*.17f,p);
   p.setAlpha(160);c.drawCircle(jcx+joyX*H*.1f,jcy+joyY*H*.1f,H*.075f,p);p.setAlpha(255);
   btn(c,W-H*.17f,H*.78f,H*.14f,"آتش",Color.rgb(200,25,25));
   btn(c,W-H*.17f,H*.5f,H*.095f,"خشاب",Color.rgb(70,70,90));
   btn(c,W-H*.42f,H*.86f,H*.095f,"درمان",Color.rgb(25,140,70));
   postInvalidateDelayed(33);
  }
  public boolean onTouchEvent(MotionEvent e){int W=getWidth(),H=getHeight();Game g=game;
   int act=e.getActionMasked(),idx=e.getActionIndex(),id=e.getPointerId(idx);
   float x=e.getX(idx),y=e.getY(idx);
   if(!g.started||g.over){if(act==MotionEvent.ACTION_DOWN){g.reset();startRain();invalidate();}return true;}
   if(act==MotionEvent.ACTION_DOWN||act==MotionEvent.ACTION_POINTER_DOWN){
    if(dist(x,y,W-H*.17f,H*.78f)<H*.16f){fireId=id;firing=true;}
    else if(dist(x,y,W-H*.17f,H*.5f)<H*.12f)g.reload();
    else if(dist(x,y,W-H*.42f,H*.86f)<H*.12f)g.heal();
    else if(x<W*.4f&&joyId==-1){joyId=id;updJoy(x,y,H);}
    else if(aimId==-1){aimId=id;lastX=x;lastY=y;}
   }else if(act==MotionEvent.ACTION_MOVE){
    for(int i=0;i<e.getPointerCount();i++){int pid=e.getPointerId(i);float px2=e.getX(i),py2=e.getY(i);
     if(pid==joyId)updJoy(px2,py2,H);
     else if(pid==aimId){g.yaw-=(px2-lastX)*.005f;g.pitch=Math.max(-.6f,Math.min(.6f,g.pitch-(py2-lastY)*.004f));lastX=px2;lastY=py2;}}
   }else if(act==MotionEvent.ACTION_UP||act==MotionEvent.ACTION_POINTER_UP||act==MotionEvent.ACTION_CANCEL){
    if(id==joyId){joyId=-1;joyX=0;joyY=0;}if(id==aimId)aimId=-1;if(id==fireId){fireId=-1;firing=false;}
   }
   return true;}
  float dist(float x,float y,float a,float b){return (float)Math.hypot(x-a,y-b);}
  void updJoy(float x,float y,int H){joyX=clamp((x-H*.22f)/(H*.14f));joyY=clamp((y-H*.76f)/(H*.14f));}
  float clamp(float v){return Math.max(-1,Math.min(1,v));}
 }

 // ---------- OpenGL (textured, lit) ----------
 class GameView extends GLSurfaceView{
  GameView(android.content.Context c){super(c);setEGLContextClientVersion(2);
   setEGLConfigChooser(8,8,8,0,16,0);setRenderer(new Rend());setRenderMode(RENDERMODE_CONTINUOUSLY);}
 }
 // vertex: pos3 uv2 col4(emissive=a) normal3 = 12 floats
 class Mesh{FloatBuffer vb;int n;Mesh(float[]a){n=a.length/13;ByteBuffer bb=ByteBuffer.allocateDirect(a.length*4);bb.order(ByteOrder.nativeOrder());vb=bb.asFloatBuffer();vb.put(a);vb.position(0);}}
 class Builder{ArrayList<Float> a=new ArrayList<Float>();
  // atlas regions 4x4
  static final int BRICK=0,STONE=1,ASPHALT=2,SIDE=3,WINLIT=4,WINDARK=5,WINFIRE=6,SHOP=7,AWNING=8,WOOD=9,METAL=10,CAR=11,CLOTH=12,SKIN=13,GUN=14,FLAME=15;
  float[] uv(int reg,float u,float v){int cx=reg%4,cy=reg/4;return new float[]{(cx+0.02f+u*0.96f)/4f,(cy+0.02f+v*0.96f)/4f};}
  void v(float x,float y,float z,float u,float vv,float r,float g,float b,float e,float nx,float ny,float nz){
   a.add(x);a.add(y);a.add(z);a.add(u);a.add(vv);a.add(r);a.add(g);a.add(b);a.add(e);a.add(.35f);a.add(nx);a.add(ny);a.add(nz);}
  void quad(float[]p1,float[]p2,float[]p3,float[]p4,int reg,float r,float g,float b,float e){
   float nx=(p2[1]-p1[1])*(p4[2]-p1[2])-(p2[2]-p1[2])*(p4[1]-p1[1]);
   float ny=(p2[2]-p1[2])*(p4[0]-p1[0])-(p2[0]-p1[0])*(p4[2]-p1[2]);
   float nz=(p2[0]-p1[0])*(p4[1]-p1[1])-(p2[1]-p1[1])*(p4[0]-p1[0]);
   float l=(float)Math.sqrt(nx*nx+ny*ny+nz*nz);if(l>0){nx/=l;ny/=l;nz/=l;}
   float[]t00=uv(reg,0,1),t10=uv(reg,1,1),t11=uv(reg,1,0),t01=uv(reg,0,0);
   v(p1[0],p1[1],p1[2],t00[0],t00[1],r,g,b,e,nx,ny,nz);
   v(p2[0],p2[1],p2[2],t10[0],t10[1],r,g,b,e,nx,ny,nz);
   v(p3[0],p3[1],p3[2],t11[0],t11[1],r,g,b,e,nx,ny,nz);
   v(p1[0],p1[1],p1[2],t00[0],t00[1],r,g,b,e,nx,ny,nz);
   v(p3[0],p3[1],p3[2],t11[0],t11[1],r,g,b,e,nx,ny,nz);
   v(p4[0],p4[1],p4[2],t01[0],t01[1],r,g,b,e,nx,ny,nz);}
  void box(float x,float y0,float z,float hx,float h,float hz,int reg,float r,float g,float b){boxE(x,y0,z,hx,h,hz,reg,r,g,b,0);}
  void boxE(float x,float y0,float z,float hx,float h,float hz,int reg,float r,float g,float b,float e){
   float y1=y0+h;
   quad(f(x-hx,y1,z+hz),f(x+hx,y1,z+hz),f(x+hx,y1,z-hz),f(x-hx,y1,z-hz),reg,r,g,b,e);
   quad(f(x-hx,y0,z+hz),f(x+hx,y0,z+hz),f(x+hx,y1,z+hz),f(x-hx,y1,z+hz),reg,r,g,b,e);
   quad(f(x+hx,y0,z-hz),f(x-hx,y0,z-hz),f(x-hx,y1,z-hz),f(x+hx,y1,z-hz),reg,r,g,b,e);
   quad(f(x+hx,y0,z+hz),f(x+hx,y0,z-hz),f(x+hx,y1,z-hz),f(x+hx,y1,z+hz),reg,r,g,b,e);
   quad(f(x-hx,y0,z-hz),f(x-hx,y0,z+hz),f(x-hx,y1,z+hz),f(x-hx,y1,z-hz),reg,r,g,b,e);}
  float[] f(float x,float y,float z){return new float[]{x,y,z};}
  Mesh build(){float[]arr=new float[a.size()];for(int i=0;i<arr.length;i++)arr[i]=a.get(i);return new Mesh(arr);}
 }
 class Rend implements GLSurfaceView.Renderer{
  int prog,aPos,aUv,aCol,aNor,aSpec,uMode,uMVP,uModel,uFog,uFlash,uTime,uRes,uCam,uLP,uLC,tex;
  Mesh street,glow,gunM,zTorso,zHead,zArm,zLeg,unitCloth,unitSkin,unitDark;
  float[] proj=new float[16],view=new float[16],mvp=new float[16],model=new float[16],tmp=new float[16];
  long last=0;float time=0;float[] rainPos=new float[900*3];float[] emb=new float[160*3];
  float fpsEma=60;int quality=2,qTimer=0;int surfW,surfH;
  String VS="attribute vec3 p;attribute vec2 uv;attribute vec4 c;attribute float spec;attribute vec3 n;"+
   "uniform mat4 m;uniform mat4 mm;varying vec4 vc;varying vec2 vuv;varying vec3 wp;varying vec3 wn;varying float d;varying float vs;"+
   "void main(){vec4 w=mm*vec4(p,1.0);wp=w.xyz;wn=mat3(mm)*n;vec4 clip=m*vec4(p,1.0);gl_Position=clip;vc=c;vuv=uv;d=clip.w;vs=spec;}";
  String FS="precision highp float;varying vec4 vc;varying vec2 vuv;varying vec3 wp;varying vec3 wn;varying float d;varying float vs;"+
   "uniform sampler2D tex;uniform vec3 fog;uniform float flash;uniform float time;uniform vec2 res;uniform vec3 cam;uniform float mode;"+
   "uniform vec3 lp[6];uniform vec3 lc[6];"+
   "float hgt(vec2 u){return dot(texture2D(tex,u).rgb,vec3(0.4,0.45,0.15));}"+
   "void main(){vec4 t=texture2D(tex,vuv);if(t.a<0.08)discard;"+
   "vec3 N=normalize(wn);"+
   "vec3 T=normalize(abs(N.y)>0.9?cross(N,vec3(1.0,0.0,0.0)):cross(N,vec3(0.0,1.0,0.0)));vec3 B=cross(N,T);"+
   "float e=0.0016;float h0=hgt(vuv);float hx=hgt(vuv+vec2(e,0.0))-h0;float hy=hgt(vuv+vec2(0.0,e))-h0;"+
   "N=normalize(N-(T*hx+B*hy)*2.6*(1.0-vc.a));"+
   "vec4 det=texture2D(tex,vuv*7.0);vec3 base=t.rgb*vc.rgb*(0.82+0.36*det.g);"+
   "vec3 V=normalize(cam-wp);float fres=pow(1.0-max(dot(N,V),0.0),3.0);"+
   "vec3 col=base*vec3(0.30,0.35,0.50);"+
   "for(int i=0;i<6;i++){vec3 L=lp[i]-wp;float dist=length(L);L/=dist;"+
   "float att=1.0/(1.0+0.07*dist+0.035*dist*dist);"+
   "col+=base*lc[i]*max(dot(N,L),0.0)*att*2.6;"+
   "vec3 H=normalize(V+L);col+=lc[i]*pow(max(dot(N,H),0.0),42.0)*vs*att*1.5;}"+
   "float wet=step(0.75,N.y)*step(wp.y,0.25);"+
   "col+=wet*fres*vec3(0.35,0.22,0.12)*1.6;"+
   "col+=fres*vec3(0.10,0.13,0.20)*(0.4+vs);"+
   "col+=base*vc.a*1.9;col*=0.92+flash;"+
   "float f=clamp(exp(-d*0.022),0.0,1.0);col=mix(fog,col,max(f,vc.a*0.88));"+
   "col=pow(col,vec3(0.90));col=mix(col,col*vec3(1.08,0.97,0.88),0.55);"+
   "vec2 q=gl_FragCoord.xy/res-0.5;col*=1.0-dot(q,q)*0.8;"+
   "float gr=fract(sin(dot(gl_FragCoord.xy+time*60.0,vec2(12.9898,78.233)))*43758.5453);"+
   "col+=(gr-0.5)*0.022;gl_FragColor=vec4(col,mode>0.5?vc.a:1.0);}";
  int shader(int t,String s){int id=GLES20.glCreateShader(t);GLES20.glShaderSource(id,s);GLES20.glCompileShader(id);return id;}

  Bitmap makeAtlas(){
   Bitmap bm=Bitmap.createBitmap(2048,2048,Bitmap.Config.ARGB_8888);
   Canvas c=new Canvas(bm);c.scale(2,2);Paint p=new Paint();Random r=new Random(7);
   for(int reg=0;reg<16;reg++){
    int ox=(reg%4)*256,oy=(reg/4)*256;c.save();c.translate(ox,oy);c.clipRect(0,0,256,256);
    switch(reg){
     case 0: // brick
      p.setColor(Color.rgb(52,38,36));c.drawRect(0,0,256,256,p);
      for(int y=0;y<8;y++)for(int x=-1;x<4;x++){int bx=x*72+(y%2)*36,by=y*32;
       p.setColor(Color.rgb(105+r.nextInt(45),58+r.nextInt(26),48+r.nextInt(20)));
       c.drawRect(bx+3,by+3,bx+69,by+29,p);
       p.setColor(Color.argb(70,0,0,0));c.drawRect(bx+3,by+24,bx+69,by+29,p);
       p.setColor(Color.argb(50,255,220,190));c.drawRect(bx+3,by+3,bx+69,by+6,p);}
      for(int i=0;i<500;i++){p.setColor(Color.argb(60,r.nextInt(60),r.nextInt(50),r.nextInt(50)));
       c.drawRect(r.nextInt(256),r.nextInt(256),3,3,p);}
      break;
     case 1: // stone
      p.setColor(Color.rgb(58,58,64));c.drawRect(0,0,256,256,p);
      for(int y=0;y<4;y++)for(int x=0;x<3;x++){int g2=88+r.nextInt(40);
       p.setColor(Color.rgb(g2,g2,g2+8));c.drawRect(x*86+4,y*64+4,x*86+82,y*64+60,p);
       p.setColor(Color.argb(80,0,0,0));c.drawRect(x*86+4,y*64+52,x*86+82,y*64+60,p);}
      for(int i=0;i<700;i++){int g2=r.nextInt(90);p.setColor(Color.argb(70,g2,g2,g2));
       c.drawRect(r.nextInt(256),r.nextInt(256),2,2,p);}
      break;
     case 2: // wet asphalt
      p.setColor(Color.rgb(26,27,34));c.drawRect(0,0,256,256,p);
      for(int i=0;i<2600;i++){int g2=30+r.nextInt(80);p.setColor(Color.argb(120,g2,g2,g2+12));
       c.drawRect(r.nextInt(256),r.nextInt(256),2,2,p);}
      for(int i=0;i<14;i++){p.setColor(Color.argb(38,140,170,220));
       c.drawOval(r.nextInt(200),r.nextInt(220),40+r.nextInt(90),14+r.nextInt(26),p);}
      p.setColor(Color.argb(90,0,0,0));
      for(int i=0;i<8;i++)c.drawRect(r.nextInt(256),0,2,256,p);
      break;
     case 3: // sidewalk
      p.setColor(Color.rgb(70,70,76));c.drawRect(0,0,256,256,p);
      for(int i=0;i<1800;i++){int g2=55+r.nextInt(70);p.setColor(Color.argb(110,g2,g2,g2));
       c.drawRect(r.nextInt(256),r.nextInt(256),2,2,p);}
      p.setColor(Color.rgb(38,38,42));c.drawRect(0,124,256,8,p);c.drawRect(124,0,8,256,p);
      break;
     case 4: case 5: case 6: // windows lit/dark/fire
      p.setColor(Color.rgb(40,32,28));c.drawRect(0,0,256,256,p);
      if(reg==4){android.graphics.LinearGradient gr=new android.graphics.LinearGradient(0,0,0,256,
        Color.rgb(255,196,96),Color.rgb(214,120,40),Shader.TileMode.CLAMP);p.setShader(gr);
       c.drawRect(18,14,238,242,p);p.setShader(null);
       p.setColor(Color.argb(120,90,40,10));c.drawRect(18,150,90,92,p);c.drawRect(170,30,68,80,p);}
      else if(reg==6){p.setColor(Color.rgb(30,12,6));c.drawRect(18,14,238,242,p);
       for(int i=0;i<26;i++){int fx=24+r.nextInt(200),fh=60+r.nextInt(150);
        p.setColor(Color.argb(220,255,90+r.nextInt(110),20));
        Path pa=new Path();pa.moveTo(fx,242);pa.lineTo(fx+13,242-fh);pa.lineTo(fx+26,242);pa.close();c.drawPath(pa,p);}
       p.setColor(Color.argb(200,255,220,130));c.drawRect(18,220,220,22,p);}
      else{android.graphics.LinearGradient gr=new android.graphics.LinearGradient(0,0,256,256,
        Color.rgb(38,52,78),Color.rgb(10,14,26),Shader.TileMode.CLAMP);p.setShader(gr);
       c.drawRect(18,14,238,242,p);p.setShader(null);
       p.setColor(Color.argb(70,190,220,255));Path pa=new Path();
       pa.moveTo(40,242);pa.lineTo(150,14);pa.lineTo(200,14);pa.lineTo(90,242);pa.close();c.drawPath(pa,p);}
      p.setColor(Color.rgb(24,18,14));c.drawRect(120,14,16,228,p);c.drawRect(18,120,220,14,p);
      p.setColor(Color.rgb(90,74,58));c.drawRect(0,0,256,14,p);c.drawRect(0,242,256,14,p);
      c.drawRect(0,0,18,256,p);c.drawRect(238,0,18,256,p);
      break;
     case 7: // shopfront with Persian sign
      p.setColor(Color.rgb(46,40,44));c.drawRect(0,0,256,256,p);
      p.setColor(Color.rgb(122,26,30));c.drawRect(0,0,256,58,p);
      p.setColor(Color.rgb(255,214,120));p.setTextAlign(Paint.Align.CENTER);p.setTextSize(38);
      p.setFakeBoldText(true);c.drawText("کافه باران",128,42,p);p.setFakeBoldText(false);
      android.graphics.LinearGradient gr2=new android.graphics.LinearGradient(0,58,0,256,
        Color.rgb(255,205,120),Color.rgb(160,90,40),Shader.TileMode.CLAMP);p.setShader(gr2);
      c.drawRect(14,70,242,242,p);p.setShader(null);
      p.setColor(Color.argb(140,70,35,10));
      c.drawRect(30,150,60,92,p);c.drawRect(120,120,14,122,p);c.drawRect(180,160,50,82,p);
      p.setColor(Color.rgb(30,24,20));c.drawRect(84,70,10,172,p);c.drawRect(162,70,10,172,p);
      break;
     case 8: // awning stripes
      for(int i=0;i<8;i++){p.setColor(i%2==0?Color.rgb(140,32,38):Color.rgb(210,196,178));
       c.drawRect(i*32,0,i*32+32,256,p);}
      p.setColor(Color.argb(70,0,0,0));c.drawRect(0,210,256,46,p);
      break;
     case 9: // wood
      p.setColor(Color.rgb(96,66,38));c.drawRect(0,0,256,256,p);
      for(int i=0;i<7;i++){p.setColor(Color.rgb(70+r.nextInt(30),46+r.nextInt(20),26));
       c.drawRect(0,i*37,256,4,p);}
      for(int i=0;i<120;i++){p.setColor(Color.argb(70,50,32,16));
       c.drawRect(r.nextInt(256),r.nextInt(256),30+r.nextInt(60),2,p);}
      p.setColor(Color.argb(160,40,26,12));c.drawRect(0,0,256,16,p);c.drawRect(0,240,256,16,p);
      c.drawRect(0,0,16,256,p);c.drawRect(240,0,16,256,p);
      break;
     case 10: // rusty metal barrel
      p.setColor(Color.rgb(74,84,96));c.drawRect(0,0,256,256,p);
      for(int i=0;i<900;i++){p.setColor(Color.argb(80,120+r.nextInt(70),60+r.nextInt(40),30));
       c.drawRect(r.nextInt(256),r.nextInt(256),4,4,p);}
      p.setColor(Color.argb(150,30,34,40));c.drawRect(0,52,256,14,p);c.drawRect(0,124,256,14,p);c.drawRect(0,196,256,14,p);
      p.setColor(Color.argb(90,220,230,240));c.drawRect(30,0,26,256,p);
      break;
     case 11: // wrecked car side
      p.setColor(Color.rgb(96,30,34));c.drawRect(0,0,256,256,p);
      for(int i=0;i<500;i++){p.setColor(Color.argb(70,40,20,18));
       c.drawRect(r.nextInt(256),r.nextInt(256),5,3,p);}
      p.setColor(Color.argb(90,255,200,180));c.drawRect(0,40,256,10,p);
      p.setColor(Color.argb(120,20,16,16));c.drawRect(0,196,256,60,p);
      p.setColor(Color.rgb(180,180,190));c.drawRect(0,120,256,8,p);
      break;
     case 12: // zombie cloth torn
      p.setColor(Color.rgb(52,64,48));c.drawRect(0,0,256,256,p);
      for(int i=0;i<900;i++){p.setColor(Color.argb(80,r.nextInt(50),60+r.nextInt(40),r.nextInt(40)));
       c.drawRect(r.nextInt(256),r.nextInt(256),4,4,p);}
      for(int i=0;i<10;i++){p.setColor(Color.argb(190,110,14,14));
       c.drawOval(r.nextInt(210),r.nextInt(210),18+r.nextInt(44),14+r.nextInt(36),p);}
      p.setColor(Color.argb(160,18,20,16));
      for(int i=0;i<7;i++){Path pa=new Path();int sx=r.nextInt(256);
       pa.moveTo(sx,256);pa.lineTo(sx+16,256-40-r.nextInt(70));pa.lineTo(sx+32,256);pa.close();c.drawPath(pa,p);}
      break;
     case 13: // zombie skin
      p.setColor(Color.rgb(126,140,104));c.drawRect(0,0,256,256,p);
      for(int i=0;i<1100;i++){p.setColor(Color.argb(80,90+r.nextInt(60),110+r.nextInt(50),70+r.nextInt(40)));
       c.drawRect(r.nextInt(256),r.nextInt(256),4,4,p);}
      for(int i=0;i<12;i++){p.setColor(Color.argb(170,96,12,12));
       c.drawOval(r.nextInt(220),r.nextInt(220),12+r.nextInt(34),10+r.nextInt(28),p);}
      p.setColor(Color.argb(120,60,70,50));
      for(int i=0;i<16;i++)c.drawRect(r.nextInt(256),r.nextInt(256),3,26+r.nextInt(50),p);
      break;
     case 14: // gun metal
      p.setColor(Color.rgb(38,40,46));c.drawRect(0,0,256,256,p);
      for(int i=0;i<1600;i++){int g2=34+r.nextInt(56);p.setColor(Color.argb(110,g2,g2,g2+8));
       c.drawRect(r.nextInt(256),r.nextInt(256),2,2,p);}
      p.setColor(Color.argb(100,200,210,225));c.drawRect(0,26,256,6,p);c.drawRect(0,150,256,4,p);
      p.setColor(Color.argb(120,120,80,50));
      for(int i=0;i<30;i++)c.drawRect(r.nextInt(256),r.nextInt(256),8,3,p);
      break;
     case 15: // flame sprite (transparent) + white corner
      p.setColor(Color.WHITE);c.drawRect(0,0,20,20,p);
      for(int i=0;i<34;i++){int fx=30+r.nextInt(196),fh=90+r.nextInt(150),fw=22+r.nextInt(30);
       p.setColor(Color.argb(150+r.nextInt(100),255,70+r.nextInt(130),16));
       Path pa=new Path();pa.moveTo(fx-fw/2,256);pa.quadTo(fx-fw/2,256-fh/2,fx,256-fh);
       pa.quadTo(fx+fw/2,256-fh/2,fx+fw/2,256);pa.close();c.drawPath(pa,p);}
      for(int i=0;i<16;i++){int fx=60+r.nextInt(140),fh=50+r.nextInt(90);
       p.setColor(Color.argb(220,255,226,150));
       Path pa=new Path();pa.moveTo(fx-12,256);pa.quadTo(fx-12,256-fh/2,fx,256-fh);
       pa.quadTo(fx+12,256-fh/2,fx+12,256);pa.close();c.drawPath(pa,p);}
      break;
    }
    // fine detail: cracks, grime, scratches (2048 atlas)
    for(int i=0;i<260;i++){p.setColor(Color.argb(50+r.nextInt(70),r.nextInt(50),r.nextInt(45),r.nextInt(45)));
     c.drawRect(r.nextInt(256),r.nextInt(256),1+r.nextInt(3),1+r.nextInt(3),p);}
    p.setStrokeWidth(1);
    for(int i=0;i<14;i++){p.setColor(Color.argb(90,10,10,12));int sx=r.nextInt(256),sy=r.nextInt(256);
     c.drawLine(sx,sy,sx+r.nextInt(60)-30,sy+r.nextInt(80),p);}
    for(int i=0;i<10;i++){p.setColor(Color.argb(46,0,0,0));
     c.drawOval(r.nextInt(200),r.nextInt(200),30+r.nextInt(70),20+r.nextInt(50),p);}
    c.restore();
   }
   return bm;
  }
  void loadTex(){
   int[]ids=new int[1];GLES20.glGenTextures(1,ids,0);tex=ids[0];
   GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,tex);
   GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MIN_FILTER,GLES20.GL_LINEAR_MIPMAP_LINEAR);
   GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_MAG_FILTER,GLES20.GL_LINEAR);
   GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_S,GLES20.GL_CLAMP_TO_EDGE);
   GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D,GLES20.GL_TEXTURE_WRAP_T,GLES20.GL_CLAMP_TO_EDGE);
   Bitmap bm=makeAtlas();GLUtils.texImage2D(GLES20.GL_TEXTURE_2D,0,bm,0);
   GLES20.glGenerateMipmap(GLES20.GL_TEXTURE_2D);bm.recycle();
  }
  public void onSurfaceCreated(GL10 gl,EGLConfig c){
   prog=GLES20.glCreateProgram();GLES20.glAttachShader(prog,shader(GLES20.GL_VERTEX_SHADER,VS));
   GLES20.glAttachShader(prog,shader(GLES20.GL_FRAGMENT_SHADER,FS));GLES20.glLinkProgram(prog);
   aPos=GLES20.glGetAttribLocation(prog,"p");aUv=GLES20.glGetAttribLocation(prog,"uv");
   aCol=GLES20.glGetAttribLocation(prog,"c");aNor=GLES20.glGetAttribLocation(prog,"n");aSpec=GLES20.glGetAttribLocation(prog,"spec");uMode=GLES20.glGetUniformLocation(prog,"mode");
   uMVP=GLES20.glGetUniformLocation(prog,"m");uModel=GLES20.glGetUniformLocation(prog,"mm");
   uFog=GLES20.glGetUniformLocation(prog,"fog");uFlash=GLES20.glGetUniformLocation(prog,"flash");
   uTime=GLES20.glGetUniformLocation(prog,"time");uRes=GLES20.glGetUniformLocation(prog,"res");
   uCam=GLES20.glGetUniformLocation(prog,"cam");uLP=GLES20.glGetUniformLocation(prog,"lp[0]");
   uLC=GLES20.glGetUniformLocation(prog,"lc[0]");
   loadTex();buildStreet();buildUnits();
   street=loadMesh("street");gunM=loadMesh("gun");zTorso=loadMesh("z_torso");zHead=loadMesh("z_head");zArm=loadMesh("z_arm");zLeg=loadMesh("z_leg");
   Random r=new Random(1);
   for(int i=0;i<900;i++){rainPos[i*3]=-16+r.nextFloat()*32;rainPos[i*3+1]=r.nextFloat()*15;rainPos[i*3+2]=-48+r.nextFloat()*64;}
   for(int i=0;i<160;i++){emb[i*3]=-9+r.nextFloat()*18;emb[i*3+1]=r.nextFloat()*7;emb[i*3+2]=-42+r.nextFloat()*48;}
   GLES20.glEnable(GLES20.GL_DEPTH_TEST);
  }
  Mesh loadMesh(String name){try{
    java.io.InputStream in=getAssets().open(name+".mesh");
    java.io.ByteArrayOutputStream bo=new java.io.ByteArrayOutputStream();byte[]buf=new byte[65536];int n;
    while((n=in.read(buf))>0)bo.write(buf,0,n);in.close();
    ByteBuffer bb=ByteBuffer.wrap(bo.toByteArray());bb.order(ByteOrder.LITTLE_ENDIAN);
    int cnt=bb.getInt();float[]a=new float[cnt*13];
    for(int i=0;i<a.length;i++)a[i]=bb.getFloat();
    return new Mesh(a);}catch(Exception e){Builder b=new Builder();b.box(0,0,0,.5f,1,.5f,Builder.STONE,1,0,0);return b.build();}}
  void buildUnits(){
   Builder b=new Builder();b.box(0,-.5f,0,.5f,1,.5f,Builder.CLOTH,1,1,1);unitCloth=b.build();
   b=new Builder();b.box(0,-.5f,0,.5f,1,.5f,Builder.SKIN,1,1,1);unitSkin=b.build();
   b=new Builder();b.box(0,-.5f,0,.5f,1,.5f,Builder.METAL,.35f,.35f,.4f);unitDark=b.build();
  }
  void buildStreet(){Builder b=new Builder(),gl=new Builder();Random r=new Random(9);
   // road in segments for texture density + center dashes
   for(int i=0;i<11;i++){float z0=14-i*6;
    b.quad(b.f(-7,0,z0),b.f(7,0,z0),b.f(7,0,z0-6),b.f(-7,0,z0-6),Builder.ASPHALT,.9f,.9f,1f,0);}
   for(int i=0;i<11;i++){float z0=14-i*6;
    b.box(-8.6f,0,z0-3,1.6f,.15f,3,Builder.SIDE,.85f,.85f,.9f);
    b.box(8.6f,0,z0-3,1.6f,.15f,3,Builder.SIDE,.85f,.85f,.9f);}
   for(int i=0;i<16;i++)b.quad(b.f(-.13f,.02f,12-i*4),b.f(.13f,.02f,12-i*4),b.f(.13f,.02f,10.4f-i*4),b.f(-.13f,.02f,10.4f-i*4),Builder.STONE,1.1f,1f,.6f,.12f);
   // puddle reflection streaks
   for(int i=0;i<34;i++){float x=-6+r.nextFloat()*12,z=10-r.nextFloat()*56;
    float warm=r.nextFloat();
    gl.quad(b.f(x-.55f,.03f,z),b.f(x+.55f,.03f,z),b.f(x+.28f,.03f,z-3f),b.f(x-.28f,.03f,z-3f),
     Builder.FLAME,.5f+.4f*warm,.28f+.2f*warm,.14f,.8f);}
   // buildings
   for(int side=-1;side<=1;side+=2)for(int i=0;i<7;i++){
    float z=8-i*9.5f,h=8.5f+r.nextFloat()*7,x=side*13.6f;
    int wall=r.nextBoolean()?Builder.BRICK:Builder.STONE;
    float tint=.75f+r.nextFloat()*.45f;
    b.box(x,0,z,3.5f,h,4.5f,wall,tint,tint*.95f,tint*.92f);
    b.box(x,h,z,3.85f,.4f,4.85f,Builder.STONE,.55f,.55f,.6f); // cornice
    b.box(x,h+.4f,z,3.2f,.5f,4.2f,Builder.STONE,.32f,.3f,.36f); // roof block
    b.box(side*10.15f,0,z,.28f,3.2f,4.5f,Builder.SHOP,1,1,1); // shopfront
    float ax=side*9.45f;
    b.quad(b.f(ax,3.2f,z-4.2f),b.f(side*10.4f,3.85f,z-4.2f),b.f(side*10.4f,3.85f,z+4.2f),b.f(ax,3.2f,z+4.2f),Builder.AWNING,1,1,1,0);
    // sign board
    gl.boxE(side*10.0f,3.9f,z,.12f,.55f,2.6f,Builder.SHOP,1.1f,1f,.95f,.55f);
    // pilasters
    b.box(side*10.05f,0,z-4.4f,.22f,h,.3f,Builder.STONE,.7f,.68f,.7f);
    b.box(side*10.05f,0,z+4.4f,.22f,h,.3f,Builder.STONE,.7f,.68f,.7f);
    float wx=side*10.08f;
    for(int wy=0;wy<5;wy++)for(int wz=0;wz<4;wz++){float yy=4.6f+wy*2.4f;if(yy>h-.9f)continue;float zz=z-3.3f+wz*2.2f;
     float t=r.nextFloat();int reg;float e;
     if(t<.4f){reg=Builder.WINLIT;e=.95f;}else if(t<.54f){reg=Builder.WINFIRE;e=1;}else{reg=Builder.WINDARK;e=.06f;}
     Builder tb=e>.5f?gl:b;
     tb.quad(b.f(wx,yy,zz-.58f),b.f(wx,yy,zz+.58f),b.f(wx,yy+1.55f,zz+.58f),b.f(wx,yy+1.55f,zz-.58f),reg,1,1,1,e);
     b.box(wx-side*.05f,yy-.13f,zz,.12f,.13f,.7f,Builder.STONE,.8f,.78f,.8f);
     if(e>.5f)gl.quad(b.f(wx-side*1.4f,.04f,zz-.4f),b.f(wx-side*1.4f,.04f,zz+.4f),
       b.f(wx-side*3.4f,.04f,zz+.22f),b.f(wx-side*3.4f,.04f,zz-.22f),Builder.FLAME,.55f,.32f,.12f,.7f);
    }
   }
   // lamps + glow sprites + reflections
   for(int i=0;i<6;i++){float z=6-i*10,x=(i%2==0?-7.7f:7.7f);
    b.box(x,0,z,.09f,4.7f,.09f,Builder.METAL,.5f,.5f,.55f);
    b.box(x-(x<0?-.5f:.5f),4.6f,z,.55f,.09f,.09f,Builder.METAL,.5f,.5f,.55f);
    float lx=x-(x<0?-1f:1f);
    gl.boxE(lx,4.42f,z,.26f,.3f,.26f,Builder.FLAME,1.3f,1.05f,.6f,1);
    glowSprite(gl,lx,4.58f,z,1.7f,1f,.72f,.34f);
    gl.quad(b.f(lx-.55f,.04f,z+.5f),b.f(lx+.55f,.04f,z+.5f),b.f(lx+.3f,.04f,z-3.8f),b.f(lx-.3f,.04f,z-3.8f),Builder.FLAME,.65f,.42f,.15f,.85f);
   }
   // props
   for(int i=0;i<18;i++){float x=(r.nextBoolean()?-1:1)*(4.6f+r.nextFloat()*2.2f),z=7-r.nextFloat()*50;
    if(r.nextBoolean()){b.box(x,0,z,.58f,1.15f,.58f,Builder.WOOD,1,1,1);
     if(r.nextBoolean())b.box(x,1.15f,z,.48f,.95f,.48f,Builder.WOOD,.9f,.9f,.9f);}
    else b.box(x,0,z,.44f,1.08f,.44f,Builder.METAL,1,1,1);}
   // debris
   for(int i=0;i<40;i++){float x=-6.5f+r.nextFloat()*13,z=10-r.nextFloat()*56;
    b.box(x,0,z,.16f+r.nextFloat()*.3f,.1f+r.nextFloat()*.16f,.16f+r.nextFloat()*.3f,
     r.nextBoolean()?Builder.STONE:Builder.WOOD,.8f,.8f,.8f);}
   // wrecked cars
   for(int i=0;i<3;i++){float x=i%2==0?-3.5f:3.7f,z=-8-i*15;
    float ct=.8f+r.nextFloat()*.5f;
    b.box(x,.32f,z,1.02f,.78f,2.35f,Builder.CAR,ct,ct,ct);
    b.box(x,1.1f,z-.25f,.9f,.64f,1.3f,Builder.WINDARK,.8f,.85f,.95f);
    b.box(x,1.74f,z-.25f,.94f,.08f,1.36f,Builder.CAR,ct*.8f,ct*.8f,ct*.8f);
    float[][]wp={{-.98f,-1.55f},{.98f,-1.55f},{-.98f,1.55f},{.98f,1.55f}};
    for(float[]w:wp)b.box(x+w[0],0,z+w[1],.24f,.58f,.24f,Builder.METAL,.22f,.22f,.24f);
    gl.boxE(x-.62f,.6f,z-2.37f,.22f,.22f,.05f,Builder.FLAME,1.2f,1f,.55f,.95f);
    gl.boxE(x+.62f,.6f,z-2.37f,.22f,.22f,.05f,Builder.FLAME,1.2f,1f,.55f,.95f);
    gl.boxE(x-.62f,.62f,z+2.37f,.22f,.18f,.05f,Builder.FLAME,1.1f,.16f,.12f,.9f);
    gl.boxE(x+.62f,.62f,z+2.37f,.22f,.18f,.05f,Builder.FLAME,1.1f,.16f,.12f,.9f);
    glowSprite(gl,x,1.1f,z-2.6f,1.5f,.9f,.7f,.35f);
   }
   b.box(0,0,-46,7,1.7f,.55f,Builder.WOOD,1,1,1);
   b.box(0,1.7f,-46,7,.32f,.45f,Builder.METAL,.8f,.5f,.45f);
   for(int i=0;i<7;i++)b.box(-6+i*2,0,-45.4f,.18f,2.3f,.18f,Builder.WOOD,.85f,.85f,.85f);
   glow=gl.build();
  }
  // radial glow: triangle fan, uv at white corner of FLAME region
  void glowSprite(Builder gl,float x,float y,float z,float rad,float r,float g,float b){
   float[]w=gl.uv(Builder.FLAME,0.03f,0.97f);
   int seg=10;
   for(int i=0;i<seg;i++){double a1=i*Math.PI*2/seg,a2=(i+1)*Math.PI*2/seg;
    gl.v(x,y,z,w[0],w[1],r,g,b,1,0,0,1);
    gl.v(x+(float)Math.cos(a1)*rad,y+(float)Math.sin(a1)*rad,z,w[0],w[1],0,0,0,1,0,0,1);
    gl.v(x+(float)Math.cos(a2)*rad,y+(float)Math.sin(a2)*rad,z,w[0],w[1],0,0,0,1,0,0,1);}
  }
  void buildGun(){Builder b=new Builder();
   b.box(0,-.02f,-.25f,.038f,.095f,.32f,Builder.GUN,1,1,1.05f);
   b.box(0,-.01f,-.52f,.045f,.07f,.16f,Builder.WOOD,.75f,.7f,.65f); // handguard
   b.box(0,.05f,-.72f,.018f,.032f,.2f,Builder.GUN,1.15f,1.15f,1.2f); // barrel
   b.box(0,.045f,-.93f,.03f,.045f,.05f,Builder.GUN,.7f,.7f,.75f); // muzzle
   b.box(0,-.17f,-.16f,.032f,.16f,.065f,Builder.GUN,.85f,.85f,.9f); // mag
   b.box(0,-.16f,.09f,.034f,.15f,.055f,Builder.WOOD,.8f,.75f,.7f); // grip
   b.box(0,-.01f,.24f,.032f,.11f,.17f,Builder.WOOD,.85f,.8f,.75f); // stock
   b.box(0,.085f,-.3f,.04f,.05f,.14f,Builder.GUN,.9f,.9f,.95f); // sight body
   b.boxE(0,.135f,-.3f,.014f,.022f,.014f,Builder.FLAME,1.4f,.15f,.15f,1); // red dot
   b.box(.012f,-.14f,-.48f,.052f,.095f,.15f,Builder.SKIN,1.05f,.95f,.85f); // hand
   b.box(.02f,-.15f,.02f,.05f,.09f,.12f,Builder.SKIN,1f,.9f,.8f);
   gunM=b.build();
  }
  public void onSurfaceChanged(GL10 gl,int w,int h){surfW=w;surfH=h;GLES20.glViewport(0,0,w,h);
   android.opengl.Matrix.perspectiveM(proj,0,68,(float)w/h,.08f,95);}
  void bind(Mesh m){m.vb.position(0);GLES20.glVertexAttribPointer(aPos,3,GLES20.GL_FLOAT,false,52,m.vb);
   m.vb.position(3);GLES20.glVertexAttribPointer(aUv,2,GLES20.GL_FLOAT,false,52,m.vb);
   m.vb.position(5);GLES20.glVertexAttribPointer(aCol,4,GLES20.GL_FLOAT,false,52,m.vb);
   m.vb.position(9);GLES20.glVertexAttribPointer(aSpec,1,GLES20.GL_FLOAT,false,52,m.vb);
   m.vb.position(10);GLES20.glVertexAttribPointer(aNor,3,GLES20.GL_FLOAT,false,52,m.vb);
   GLES20.glEnableVertexAttribArray(aPos);GLES20.glEnableVertexAttribArray(aUv);
   GLES20.glEnableVertexAttribArray(aCol);GLES20.glEnableVertexAttribArray(aNor);GLES20.glEnableVertexAttribArray(aSpec);}
  void draw(Mesh m,float[]mm){android.opengl.Matrix.multiplyMM(mvp,0,proj,0,mm,0);
   GLES20.glUniformMatrix4fv(uMVP,1,false,mvp,0);
   GLES20.glUniformMatrix4fv(uModel,1,false,mm,0);
   bind(m);GLES20.glDrawArrays(GLES20.GL_TRIANGLES,0,m.n);}
  // draw unit box part: position, yaw/pitch/roll deg, scale
  void part(Mesh m,float x,float y,float z,float yaw,float pitch,float sx,float sy,float sz){
   android.opengl.Matrix.setIdentityM(model,0);
   android.opengl.Matrix.translateM(model,0,x,y,z);
   android.opengl.Matrix.rotateM(model,0,yaw,0,1,0);
   android.opengl.Matrix.rotateM(model,0,pitch,1,0,0);
   android.opengl.Matrix.scaleM(model,0,sx,sy,sz);
   android.opengl.Matrix.multiplyMM(tmp,0,view,0,model,0);
   draw(m,tmp);}
  void drawZombie(Game.Z z){
   float yaw=(float)Math.toDegrees(Math.atan2(game.px-z.x,game.pz-z.z));
   float sw=(float)Math.sin(z.ph),fall=z.fall;
   float baseY=-fall*.5f,pitch=fall*-80f;
   float fx=(float)Math.sin(Math.toRadians(yaw)),fz=(float)Math.cos(Math.toRadians(yaw));
   float rx=fz,rz=-fx;
   float hipY=.95f+baseY;
   part(zLeg,z.x+rx*-.17f,hipY,z.z+rz*-.17f,yaw,sw*30f+pitch,1,1,1);
   part(zLeg,z.x+rx*.17f,hipY,z.z+rz*.17f,yaw,-sw*30f+pitch,1,1,1);
   part(zTorso,z.x-fx*fall*.45f,1.32f+baseY,z.z-fz*fall*.45f,yaw,pitch+7f,1,1,1);
   float ab=(float)Math.sin(z.ph*1.7f)*7f;
   part(zArm,z.x+rx*-.42f-fx*fall*.4f,1.62f+baseY,z.z+rz*-.42f-fz*fall*.4f,yaw,-82f+ab+pitch,1,1,1);
   part(zArm,z.x+rx*.42f-fx*fall*.4f,1.62f+baseY,z.z+rz*.42f-fz*fall*.4f,yaw,-82f-ab+pitch,1,1,1);
   part(zHead,z.x-fx*fall*.8f,1.95f+baseY,z.z-fz*fall*.8f,yaw,pitch+12f+(float)Math.sin(z.ph*.7f)*4f,1,1,1);
  }
  public void onDrawFrame(GL10 gl){
   long now=System.nanoTime();float dt=last==0?.016f:Math.min(.05f,(now-last)/1e9f);last=now;time+=dt;
   // auto quality
   fpsEma=fpsEma*.95f+(1f/Math.max(dt,.001f))*.05f;
   if(++qTimer>90){qTimer=0;
    if(fpsEma<42&&quality>0)quality--;
    else if(fpsEma>57&&quality<2)quality++;}
   game.update(dt);Game g=game;
   float lt=g.lightning;
   GLES20.glClearColor(.04f+lt*.45f,.045f+lt*.45f,.09f+lt*.55f,1);
   GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT|GLES20.GL_DEPTH_BUFFER_BIT);
   GLES20.glUseProgram(prog);GLES20.glUniform1f(uMode,0);
   GLES20.glActiveTexture(GLES20.GL_TEXTURE0);GLES20.glBindTexture(GLES20.GL_TEXTURE_2D,tex);
   GLES20.glUniform1i(GLES20.glGetUniformLocation(prog,"tex"),0);
   GLES20.glUniform3f(uFog,.06f+lt*.38f,.055f+lt*.38f,.1f+lt*.48f);
   GLES20.glUniform1f(uFlash,g.flash*.55f+lt*.7f);
   GLES20.glUniform1f(uTime,time);
   GLES20.glUniform2f(uRes,surfW,surfH);
   GLES20.glUniform3f(uCam,g.px,1.62f,g.pz);
   // lights: 3 nearest lamps, 2 fires, muzzle
   float[]lp=new float[18],lc=new float[18];
   float flick=.85f+.3f*(float)Math.sin(time*13)+.12f*(float)Math.sin(time*29);
   float[][]lampPos={{-6.7f,4.6f,6},{6.7f,4.6f,-4},{-6.7f,4.6f,-14},{6.7f,4.6f,-24},{-6.7f,4.6f,-34},{6.7f,4.6f,-44}};
   java.util.Arrays.sort(lampPos,new java.util.Comparator<float[]>(){
    public int compare(float[]a,float[]b2){return Float.compare(Math.abs(a[2]-game.pz),Math.abs(b2[2]-game.pz));}});
   for(int i=0;i<3;i++){lp[i*3]=lampPos[i][0];lp[i*3+1]=lampPos[i][1];lp[i*3+2]=lampPos[i][2];
    lc[i*3]=1.0f;lc[i*3+1]=.68f;lc[i*3+2]=.32f;}
   lp[9]=-8.6f;lp[10]=1.6f;lp[11]=g.pz-9;lc[9]=1.2f*flick;lc[10]=.45f*flick;lc[11]=.12f;
   lp[12]=8.6f;lp[13]=1.6f;lp[14]=g.pz-17;lc[12]=1.2f*(2-flick);lc[13]=.45f*(2-flick);lc[14]=.12f;
   lp[15]=g.px;lp[16]=1.6f;lp[17]=g.pz-1;
   float mf=g.flash*2.2f;lc[15]=mf;lc[16]=mf*.75f;lc[17]=mf*.4f;
   GLES20.glUniform3fv(uLP,6,lp,0);GLES20.glUniform3fv(uLC,6,lc,0);
   float shx=(float)(Math.random()-.5)*g.shake*.15f,shy=(float)(Math.random()-.5)*g.shake*.15f;
   float bob=(Math.abs(joyX)+Math.abs(joyY))>.1f?(float)Math.sin(time*9)*.045f:0;
   android.opengl.Matrix.setIdentityM(view,0);
   android.opengl.Matrix.rotateM(view,0,(float)Math.toDegrees(-g.pitch),1,0,0);
   android.opengl.Matrix.rotateM(view,0,(float)Math.toDegrees(g.yaw),0,1,0);
   android.opengl.Matrix.translateM(view,0,-g.px+shx,-1.62f-bob+shy,-g.pz);
   draw(street,view);
   for(Game.Z z:g.zs)drawZombie(z);
   // additive: glow, flames, embers, splashes
   GLES20.glEnable(GLES20.GL_BLEND);GLES20.glBlendFunc(GLES20.GL_ONE,GLES20.GL_ONE);
   GLES20.glDepthMask(false);
   draw(glow,view);
   float crx=(float)Math.cos(g.yaw),crz=(float)-Math.sin(g.yaw);
   Builder fb=new Builder();
   for(int i=0;i<8;i++){float x=(i%2==0?-8.7f:8.7f),z=-3-i*6.2f;
    float fl=.85f+.3f*(float)Math.sin(time*11+i*2.3f)+.1f*(float)Math.sin(time*23+i);
    float wdt=1.15f,hgt=2.7f*fl;
    fb.quad(fb.f(x-crx*wdt,0,z-crz*wdt),fb.f(x+crx*wdt,0,z+crz*wdt),
     fb.f(x+crx*wdt*.7f,hgt,z+crz*wdt*.7f),fb.f(x-crx*wdt*.7f,hgt,z-crz*wdt*.7f),
     Builder.FLAME,1.15f,1f,.95f,1);
    glowSprite(fb,x,1.1f,z,2.3f*fl,.55f,.24f,.06f);}
   // fog layers
   for(int i=0;i<4;i++){float z=g.pz-12-i*9;
    fb.quad(fb.f(-11,.2f,z),fb.f(11,.2f,z),fb.f(11,3.2f,z),fb.f(-11,3.2f,z),
     Builder.FLAME,.05f,.06f,.09f,.35f);}
   // embers
   int embN=quality==2?160:quality==1?90:40;
   float[]wht=fb.uv(Builder.FLAME,0.03f,0.97f);
   for(int i=0;i<embN;i++){float y=(emb[i*3+1]+time*.55f)%7f;
    float x=emb[i*3]+(float)Math.sin(time*2+i)*.3f,z=emb[i*3+2];
    float s=.035f;
    fb.quad(fb.f(x-s,y,z),fb.f(x+s,y,z),fb.f(x+s,y+s*2,z),fb.f(x-s,y+s*2,z),Builder.FLAME,1.2f,.5f,.12f,1);}
   // rain splashes on ground
   int splN=quality==2?70:35;
   for(int i=0;i<splN;i++){float ph=(time*2.2f+i*.37f)%1f;
    float x=-7+((i*37)%140)/10f,z=g.pz+4-((i*53)%300)/10f;
    float s=.06f+ph*.22f,br=(1-ph)*.5f;
    fb.quad(fb.f(x-s,.04f,z),fb.f(x+s,.04f,z),fb.f(x+s,.04f,z-s*.6f),fb.f(x-s,.04f,z-s*.6f),
     Builder.FLAME,br*.8f,br*.9f,br*1.1f,.7f);}
   // blood burst
   if(g.bloodT>0){g.bloodT-=dt*1.6f;float bt=1-Math.max(0,g.bloodT);
    for(int i=0;i<46;i++){double a=i*2.39996;float rr=bt*(0.25f+(i%7)*0.14f);
     float x=g.bloodX+(float)Math.cos(a)*rr,y=(g.bloodHead?1.9f:1.35f)+(float)Math.sin(a*3)*rr*.6f-bt*bt*.7f,z=g.bloodZ+(float)Math.sin(a)*rr;
     float s2=.045f*(1-bt*.5f);
     fb.quad(fb.f(x-s2,y,z),fb.f(x+s2,y,z),fb.f(x+s2,y+s2*2,z),fb.f(x-s2,y+s2*2,z),Builder.FLAME,.85f,.07f,.06f,1);}}
   draw(fb.build(),view);
   // smoke (alpha blended)
   GLES20.glBlendFunc(GLES20.GL_SRC_ALPHA,GLES20.GL_ONE_MINUS_SRC_ALPHA);
   GLES20.glUniform1f(uMode,1);
   Builder sb=new Builder();
   for(int i=0;i<7;i++){float x=(i%2==0?-8.7f:8.7f),z=-3-i*6.2f;
    for(int k=0;k<3;k++){float ph=(time*.14f+k*.33f+i*.17f)%1f;
     float y=2.2f+ph*5.5f,wdt=1.1f+ph*2.6f,al=(1-ph)*.30f;
     sb.quad(sb.f(x-crx*wdt,y,z-crz*wdt),sb.f(x+crx*wdt,y,z+crz*wdt),
      sb.f(x+crx*wdt,y+wdt*1.5f,z+crz*wdt),sb.f(x-crx*wdt,y+wdt*1.5f,z-crz*wdt),
      Builder.FLAME,.16f,.15f,.17f,al);}}
   draw(sb.build(),view);
   GLES20.glUniform1f(uMode,0);
   GLES20.glBlendFunc(GLES20.GL_ONE,GLES20.GL_ONE);
   // muzzle flash sprite
   if(g.flash>.25f){Builder mf2=new Builder();
    mf2.quad(mf2.f(.02f,-.5f,-1.15f),mf2.f(.46f,-.5f,-1.15f),mf2.f(.46f,-.02f,-1.15f),mf2.f(.02f,-.02f,-1.15f),
     Builder.FLAME,1.5f,1.15f,.6f,1);
    float[]id=new float[16];android.opengl.Matrix.setIdentityM(id,0);draw(mf2.build(),id);}
   GLES20.glDepthMask(true);
   // rain streaks
   int rainN=quality==2?900:quality==1?550:300;
   Builder rb=new Builder();
   for(int i=0;i<rainN;i++){float y=rainPos[i*3+1]-((time*12)%15);if(y<0)y+=15;
    float x=rainPos[i*3],z=rainPos[i*3+2];
    rb.v(x,y,z,wht[0],wht[1],.4f,.5f,.7f,.65f,0,1,0);
    rb.v(x+.07f,y-.6f,z,wht[0],wht[1],.25f,.32f,.48f,.65f,0,1,0);}
   Mesh rm=rb.build();
   android.opengl.Matrix.multiplyMM(mvp,0,proj,0,view,0);
   GLES20.glUniformMatrix4fv(uMVP,1,false,mvp,0);
   GLES20.glUniformMatrix4fv(uModel,1,false,view,0);
   bind(rm);GLES20.glDrawArrays(GLES20.GL_LINES,0,rm.n);
   GLES20.glDisable(GLES20.GL_BLEND);
   // gun viewmodel
   GLES20.glClear(GLES20.GL_DEPTH_BUFFER_BIT);
   float[]gm=new float[16];android.opengl.Matrix.setIdentityM(gm,0);
   android.opengl.Matrix.translateM(gm,0,.24f,-.3f+bob*.5f+g.flash*.05f,-.55f+g.flash*.07f);
   android.opengl.Matrix.rotateM(gm,0,g.flash*4+(g.reloadT>0?-24f*(float)Math.sin(Math.min(1,(1.4f-g.reloadT)/1.4f)*Math.PI):0),1,0,0);
   draw(gunM,gm);
  }
 }
}
