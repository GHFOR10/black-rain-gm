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
   if(best!=null){best.hp-=bestHead?120:34;score+=bestHead?150:50;play(sHit,.8f);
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

 // ---------- OpenGL ----------
 class GameView extends GLSurfaceView{
  GameView(android.content.Context c){super(c);setEGLContextClientVersion(2);
   setEGLConfigChooser(8,8,8,0,16,0);setRenderer(new Rend());setRenderMode(RENDERMODE_CONTINUOUSLY);}
 }
 class Mesh{FloatBuffer vb;int n;Mesh(float[]a){n=a.length/7;ByteBuffer bb=ByteBuffer.allocateDirect(a.length*4);bb.order(ByteOrder.nativeOrder());vb=bb.asFloatBuffer();vb.put(a);vb.position(0);}}
 class Builder{ArrayList<Float> a=new ArrayList<Float>();
  void v(float x,float y,float z,float r,float g,float b,float e){a.add(x);a.add(y);a.add(z);a.add(r);a.add(g);a.add(b);a.add(e);}
  void tri(float[]p1,float[]p2,float[]p3,float r,float g,float b,float e){v(p1[0],p1[1],p1[2],r,g,b,e);v(p2[0],p2[1],p2[2],r,g,b,e);v(p3[0],p3[1],p3[2],r,g,b,e);}
  void quad(float[]p1,float[]p2,float[]p3,float[]p4,float r,float g,float b,float e){tri(p1,p2,p3,r,g,b,e);tri(p1,p3,p4,r,g,b,e);}
  // box centered x,z, base y0 height h, half extents hx,hz, shade sides
  void box(float x,float y0,float z,float hx,float h,float hz,float r,float g,float b){boxE(x,y0,z,hx,h,hz,r,g,b,0);}
  void boxE(float x,float y0,float z,float hx,float h,float hz,float r,float g,float b,float e){
   float y1=y0+h;
   quad(f(x-hx,y1,z-hz),f(x+hx,y1,z-hz),f(x+hx,y1,z+hz),f(x-hx,y1,z+hz),r*1.25f,g*1.25f,b*1.25f,e); // top
   quad(f(x-hx,y0,z+hz),f(x+hx,y0,z+hz),f(x+hx,y1,z+hz),f(x-hx,y1,z+hz),r,g,b,e); // +z
   quad(f(x+hx,y0,z-hz),f(x-hx,y0,z-hz),f(x-hx,y1,z-hz),f(x+hx,y1,z-hz),r*.75f,g*.75f,b*.75f,e); // -z
   quad(f(x+hx,y0,z+hz),f(x+hx,y0,z-hz),f(x+hx,y1,z-hz),f(x+hx,y1,z+hz),r*.9f,g*.9f,b*.9f,e); // +x
   quad(f(x-hx,y0,z-hz),f(x-hx,y0,z+hz),f(x-hx,y1,z+hz),f(x-hx,y1,z-hz),r*.6f,g*.6f,b*.6f,e); // -x
  }
  float[] f(float x,float y,float z){return new float[]{x,y,z};}
  Mesh build(){float[]arr=new float[a.size()];for(int i=0;i<arr.length;i++)arr[i]=a.get(i);return new Mesh(arr);}
 }
 class Rend implements GLSurfaceView.Renderer{
  int prog,aPos,aCol,uMVP,uFog,uFlash;Mesh street,glow,gunM;float[] proj=new float[16],view=new float[16],mvp=new float[16],model=new float[16];
  long last=0;float time=0;float[] rainPos=new float[500*3];Mesh rainMesh,emberMesh;float[] emb=new float[120*3];
  String VS="attribute vec3 p;attribute vec4 c;uniform mat4 m;varying vec4 vc;varying float d;"+
   "void main(){vec4 wp=m*vec4(p,1.0);gl_Position=wp;vc=c;d=wp.w;}";
  String FS="precision mediump float;varying vec4 vc;varying float d;uniform vec3 fog;uniform float flash;"+
   "void main(){float f=clamp(exp(-d*0.028),0.0,1.0);vec3 col=vc.rgb*(0.85+flash);"+
   "col=mix(fog,col,max(f,vc.a));gl_FragColor=vec4(col,1.0);}";
  int shader(int t,String s){int id=GLES20.glCreateShader(t);GLES20.glShaderSource(id,s);GLES20.glCompileShader(id);return id;}
  public void onSurfaceCreated(GL10 gl,EGLConfig c){
   prog=GLES20.glCreateProgram();GLES20.glAttachShader(prog,shader(GLES20.GL_VERTEX_SHADER,VS));
   GLES20.glAttachShader(prog,shader(GLES20.GL_FRAGMENT_SHADER,FS));GLES20.glLinkProgram(prog);
   aPos=GLES20.glGetAttribLocation(prog,"p");aCol=GLES20.glGetAttribLocation(prog,"c");
   uMVP=GLES20.glGetUniformLocation(prog,"m");uFog=GLES20.glGetUniformLocation(prog,"fog");uFlash=GLES20.glGetUniformLocation(prog,"flash");
   buildStreet();buildGun();
   Random r=new Random(1);for(int i=0;i<500;i++){rainPos[i*3]=-14+r.nextFloat()*28;rainPos[i*3+1]=r.nextFloat()*14;rainPos[i*3+2]=-45+r.nextFloat()*60;}
   for(int i=0;i<120;i++){emb[i*3]=-8+r.nextFloat()*16;emb[i*3+1]=r.nextFloat()*6;emb[i*3+2]=-40+r.nextFloat()*45;}
   GLES20.glEnable(GLES20.GL_DEPTH_TEST);
  }
  void buildStreet(){Builder b=new Builder(),gl=new Builder();Random r=new Random(9);
   // road + sidewalks
   b.quad(b.f(-7,0,14),b.f(7,0,14),b.f(7,0,-52),b.f(-7,0,-52),.10f,.10f,.13f,0);
   b.box(-8.6f,0,-19,1.6f,.14f,33,.16f,.15f,.17f);b.box(8.6f,0,-19,1.6f,.14f,33,.16f,.15f,.17f);
   for(int i=0;i<16;i++)b.quad(b.f(-.12f,.02f,12-i*4),b.f(.12f,.02f,12-i*4),b.f(.12f,.02f,10.4f-i*4),b.f(-.12f,.02f,10.4f-i*4),.55f,.5f,.3f,0);
   // wet reflection streaks + puddles (glow batch, emissive=1)
   for(int i=0;i<26;i++){float x=-6+r.nextFloat()*12,z=10-r.nextFloat()*55;
    gl.quad(b.f(x-.5f,.03f,z),b.f(x+.5f,.03f,z),b.f(x+.25f,.03f,z-2.6f),b.f(x-.25f,.03f,z-2.6f),.28f,.16f,.05f,.85f);}
   // buildings
   for(int side=-1;side<=1;side+=2)for(int i=0;i<7;i++){
    float z=8-i*9.5f,h=8+r.nextFloat()*7,x=side*13.5f;
    float cr=.16f+r.nextFloat()*.1f,cg=.12f+r.nextFloat()*.07f,cb=.12f+r.nextFloat()*.08f;
    b.box(x,0,z,3.4f,h,4.4f,cr,cg,cb);
    b.box(x,h,z,3.7f,.35f,4.7f,cr*.6f,cg*.6f,cb*.6f); // cornice
    b.box(side*10.2f,0,z,0.25f,3.1f,4.4f,cr*1.3f,cg*1.2f,cb*1.1f); // shopfront
    // awning
    float ax=side*9.6f;gl.quad(b.f(ax,3.15f,z-4),b.f(side*10.4f,3.7f,z-4),b.f(side*10.4f,3.7f,z+4),b.f(ax,3.15f,z+4),.35f,.1f,.12f,.25f);
    // windows on street face
    float wx=side*10.05f;
    for(int wy=0;wy<4;wy++)for(int wz=0;wz<4;wz++){float yy=4.2f+wy*2.5f;if(yy>h-.8f)continue;float zz=z-3.3f+wz*2.2f;
     float t=r.nextFloat();float wr,wg,wb,e;
     if(t<.38f){wr=1;wg=.62f;wb=.22f;e=.95f;}else if(t<.5f){wr=1;wg=.3f;wb=.08f;e=1;}else{wr=.05f;wg=.07f;wb=.12f;e=.1f;}
     Builder tb=e>.5f?gl:b;
     tb.quad(b.f(wx,yy,zz-.55f),b.f(wx,yy,zz+.55f),b.f(wx,yy+1.5f,zz+.55f),b.f(wx,yy+1.5f,zz-.55f),wr,wg,wb,e);
     b.box(wx-side*.06f,yy-.12f,zz,.1f,.12f,.68f,cr*1.6f,cg*1.6f,cb*1.6f); // sill
    }
   }
   // lamps
   for(int i=0;i<6;i++){float z=6-i*10,x=(i%2==0?-7.6f:7.6f);
    b.box(x,0,z,.09f,4.6f,.09f,.08f,.08f,.1f);
    gl.boxE(x,4.55f,z,.28f,.34f,.28f,1,.72f,.3f,1);
    gl.quad(b.f(x-.5f,.04f,z+.4f),b.f(x+.5f,.04f,z+.4f),b.f(x+.3f,.04f,z-3.4f),b.f(x-.3f,.04f,z-3.4f),.5f,.32f,.1f,.8f);
   }
   // crates/barrels/cars/barricade
   for(int i=0;i<14;i++){float x=(r.nextBoolean()?-1:1)*(4.5f+r.nextFloat()*2),z=6-r.nextFloat()*48;
    if(r.nextBoolean())b.box(x,0,z,.55f,1.1f,.55f,.32f,.22f,.12f);else b.box(x,0,z,.42f,1.05f,.42f,.25f,.28f,.32f);}
   for(int i=0;i<3;i++){float x=i%2==0?-3.4f:3.6f,z=-8-i*15;
    b.box(x,.35f,z,1.0f,.75f,2.3f,.2f,.08f,.1f);b.box(x,1.1f,z-.2f,.88f,.62f,1.25f,.1f,.12f,.18f);
    b.box(x-.95f,0,z-1.5f,.22f,.55f,.22f,.03f,.03f,.03f);b.box(x+.95f,0,z-1.5f,.22f,.55f,.22f,.03f,.03f,.03f);
    b.box(x-.95f,0,z+1.5f,.22f,.55f,.22f,.03f,.03f,.03f);b.box(x+.95f,0,z+1.5f,.22f,.55f,.22f,.03f,.03f,.03f);
    gl.boxE(x-.6f,.62f,z-2.32f,.2f,.2f,.05f,1,.8f,.4f,.9f);gl.boxE(x+.6f,.62f,z-2.32f,.2f,.2f,.05f,1,.8f,.4f,.9f);}
   b.box(0,0,-46,7,1.6f,.5f,.3f,.2f,.12f);b.box(0,1.6f,-46,7,.3f,.4f,.4f,.12f,.08f);
   street=b.build();glow=gl.build();
  }
  void buildGun(){Builder b=new Builder();
   b.box(0,-.02f,-.25f,.035f,.09f,.3f,.07f,.07f,.09f); // receiver
   b.box(0,.045f,-.62f,.02f,.035f,.22f,.12f,.12f,.14f); // barrel
   b.box(0,-.16f,-.18f,.03f,.15f,.06f,.1f,.08f,.06f); // mag
   b.box(0,-.15f,.08f,.032f,.14f,.05f,.09f,.07f,.05f); // grip
   b.box(0,.0f,.22f,.03f,.1f,.16f,.08f,.06f,.05f); // stock
   b.box(0,.1f,-.3f,.012f,.05f,.012f,.15f,.15f,.15f); // sight
   b.boxE(0,.13f,-.3f,.012f,.02f,.012f,1,.1f,.1f,1); // red dot
   b.box(.01f,-.13f,-.45f,.05f,.09f,.14f,.55f,.4f,.3f); // hand
   gunM=b.build();
  }
  Mesh zombieMesh(Game.Z z,float t){Builder b=new Builder();
   float sw=(float)Math.sin(z.ph)*.35f,fall=z.fall*1.5f;
   float y0=-fall*.2f;
   // legs
   b.box(z.x-.16f,y0,z.z+sw*.4f,.11f,.85f,.13f,.12f,.14f,.16f);
   b.box(z.x+.16f,y0,z.z-sw*.4f,.11f,.85f,.13f,.1f,.12f,.14f);
   // torso tilted by fall
   b.box(z.x,.82f-fall*.5f,z.z-fall*.6f,.3f,.72f,.19f,.22f,.3f,.2f);
   b.boxE(z.x,1.05f-fall*.5f,z.z+.2f-fall*.6f,.16f,.3f,.02f,.45f,.06f,.06f,.35f); // wound
   // arms reaching +z toward player approx
   b.box(z.x-.42f,1.05f-fall*.5f,z.z+.35f,.09f,.16f,.42f,.3f,.38f,.28f);
   b.box(z.x+.42f,1.05f-fall*.5f,z.z+.35f,.09f,.16f,.42f,.28f,.36f,.26f);
   // head
   b.box(z.x,1.52f-fall*.7f,z.z-fall*.8f,.17f,.34f,.17f,.45f,.52f,.4f);
   b.box(z.x,1.86f-fall*.7f,z.z-fall*.8f,.18f,.09f,.18f,.08f,.07f,.06f); // hair
   b.boxE(z.x-.07f,1.68f-fall*.7f,z.z+.18f-fall*.8f,.03f,.045f,.01f,1,.08f,.05f,1);
   b.boxE(z.x+.07f,1.68f-fall*.7f,z.z+.18f-fall*.8f,.03f,.045f,.01f,1,.08f,.05f,1);
   return b.build();
  }
  public void onSurfaceChanged(GL10 gl,int w,int h){GLES20.glViewport(0,0,w,h);
   android.opengl.Matrix.perspectiveM(proj,0,68,(float)w/h,.1f,90);}
  void draw(Mesh m,float[]mm){android.opengl.Matrix.multiplyMM(mvp,0,proj,0,mm,0);
   GLES20.glUniformMatrix4fv(uMVP,1,false,mvp,0);
   m.vb.position(0);GLES20.glVertexAttribPointer(aPos,3,GLES20.GL_FLOAT,false,28,m.vb);
   m.vb.position(3);GLES20.glVertexAttribPointer(aCol,4,GLES20.GL_FLOAT,false,28,m.vb);
   GLES20.glEnableVertexAttribArray(aPos);GLES20.glEnableVertexAttribArray(aCol);
   GLES20.glDrawArrays(GLES20.GL_TRIANGLES,0,m.n);}
  public void onDrawFrame(GL10 gl){
   long now=System.nanoTime();float dt=last==0?.016f:Math.min(.05f,(now-last)/1e9f);last=now;time+=dt;
   game.update(dt);Game g=game;
   float lt=g.lightning;
   GLES20.glClearColor(.05f+lt*.5f,.05f+lt*.5f,.1f+lt*.6f,1);
   GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT|GLES20.GL_DEPTH_BUFFER_BIT);
   GLES20.glUseProgram(prog);
   GLES20.glUniform3f(uFog,.07f+lt*.4f,.06f+lt*.4f,.11f+lt*.5f);
   GLES20.glUniform1f(uFlash,g.flash*.7f+lt*.8f);
   float shx=(float)(Math.random()-.5)*g.shake*.15f,shy=(float)(Math.random()-.5)*g.shake*.15f;
   float bob=(Math.abs(joyX)+Math.abs(joyY))>.1f?(float)Math.sin(time*9)*.045f:0;
   android.opengl.Matrix.setIdentityM(view,0);
   android.opengl.Matrix.rotateM(view,0,(float)Math.toDegrees(-g.pitch),1,0,0);
   android.opengl.Matrix.rotateM(view,0,(float)Math.toDegrees(g.yaw),0,1,0);
   android.opengl.Matrix.translateM(view,0,-g.px+shx,-1.62f-bob+shy,-g.pz);
   draw(street,view);
   // glow additive
   GLES20.glEnable(GLES20.GL_BLEND);GLES20.glBlendFunc(GLES20.GL_ONE,GLES20.GL_ONE);GLES20.glDepthMask(false);
   draw(glow,view);
   // fire billboards flicker
   Builder fb=new Builder();Random fr=new Random(3);
   for(int i=0;i<8;i++){float x=(i%2==0?-8.8f:8.8f),z=-4-i*6,fl=.8f+.35f*(float)Math.sin(time*11+i*2.3f);
    fb.quad(fb.f(x-.9f,0,z),fb.f(x+.9f,0,z),fb.f(x+.45f,2.4f*fl,z),fb.f(x-.45f,2.4f*fl,z),.85f,.32f,.05f,.9f);
    fb.quad(fb.f(x-.45f,0,z),fb.f(x+.45f,0,z),fb.f(x+.2f,1.5f*fl,z),fb.f(x-.2f,1.5f*fl,z),1,.75f,.25f,1);}
   draw(fb.build(),view);
   // muzzle flash
   if(g.flash>.3f){Builder mf=new Builder();
    mf.quad(mf.f(-.16f,-.32f,-1.05f),mf.f(.3f,-.32f,-1.05f),mf.f(.3f,.08f,-1.05f),mf.f(-.16f,.08f,-1.05f),1,.8f,.35f,1);
    float[]id=new float[16];android.opengl.Matrix.setIdentityM(id,0);draw(mf.build(),id);}
   GLES20.glDepthMask(true);GLES20.glDisable(GLES20.GL_BLEND);
   // zombies
   for(Game.Z z:g.zs)draw(zombieMesh(z,time),view);
   // rain lines
   Builder rb=new Builder();
   for(int i=0;i<500;i++){float y=rainPos[i*3+1]-((time*11)%14);if(y<0)y+=14;
    float x=rainPos[i*3]+g.px*.0f,z=rainPos[i*3+2];
    rb.v(x,y,z,.55f,.65f,.85f,.55f);rb.v(x+.06f,y-.55f,z,.55f,.65f,.85f,.55f);}
   Mesh rm=rb.build();android.opengl.Matrix.multiplyMM(mvp,0,proj,0,view,0);GLES20.glUniformMatrix4fv(uMVP,1,false,mvp,0);
   rm.vb.position(0);GLES20.glVertexAttribPointer(aPos,3,GLES20.GL_FLOAT,false,28,rm.vb);
   rm.vb.position(3);GLES20.glVertexAttribPointer(aCol,4,GLES20.GL_FLOAT,false,28,rm.vb);
   GLES20.glDrawArrays(GLES20.GL_LINES,0,rm.n);
   // gun viewmodel
   GLES20.glClear(GLES20.GL_DEPTH_BUFFER_BIT);
   float[]gm=new float[16];android.opengl.Matrix.setIdentityM(gm,0);
   android.opengl.Matrix.translateM(gm,0,.24f,-.3f+bob*.5f+g.flash*.05f,-.55f+g.flash*.07f);
   android.opengl.Matrix.rotateM(gm,0,g.flash*4,1,0,0);
   draw(gunM,gm);
  }
 }
}
