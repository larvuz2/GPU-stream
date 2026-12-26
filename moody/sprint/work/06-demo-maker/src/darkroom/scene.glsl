// A dawn over a mountain lake, painted from noise: the photo that LightCraft develops.
precision highp float;
uniform vec2 res;

float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*noise(p);p=p*2.03+7.1;a*=.5;}return s;}
float ridged(vec2 p){float a=.55,s=0.;for(int i=0;i<6;i++){float n=1.-abs(noise(p)*2.-1.);s+=a*n*n;p=p*2.07+3.3;a*=.5;}return s;}

const float HORIZON=.40;
const vec2 SUN=vec2(.62,.585);

vec3 sky(vec2 uv){
  float t=clamp((uv.y-HORIZON)/(1.-HORIZON),0.,1.);
  vec3 c=mix(vec3(1.0,.55,.24),vec3(.93,.34,.36),smoothstep(0.,.28,t));
  c=mix(c,vec3(.38,.23,.52),smoothstep(.22,.55,t));
  c=mix(c,vec3(.05,.09,.27),smoothstep(.5,1.,t));
  vec2 d=(uv-SUN)*vec2(res.x/res.y,1.);
  float r=length(d);
  c+=vec3(1.0,.62,.25)*.55*exp(-r*9.)+vec3(1.,.5,.2)*.2*exp(-r*3.);
  c=mix(c,vec3(1.,.93,.72),smoothstep(.036,.031,r));
  // long clouds lit from below
  vec2 q=vec2(uv.x*2.2,uv.y*13.);
  float n=fbm(q+vec2(fbm(q*.6)*2.4,0.));
  float cl=smoothstep(.50,.78,n)*smoothstep(.04,.18,t)*(1.-smoothstep(.75,1.,t));
  float under=clamp((n-fbm(q+vec2(fbm(q*.6)*2.4,-.45)))*5.+.35,0.,1.);
  vec3 cc=mix(vec3(.22,.13,.32),mix(vec3(1.,.62,.34),vec3(.93,.36,.45),t*1.6),under);
  c=mix(c,cc,cl*.9);
  vec2 sg=floor(uv*res/3.);
  c+=step(.9984,hash(sg+fract(sg.yx*.113)))*smoothstep(.55,.9,t)*(1.-cl)*.6*hash(sg+3.);
  return c;
}

float height(float x,float i){
  float base=mix(.565,.425,i/4.);
  float amp=mix(.150,.050,i/4.);
  float peak=(i<.5)?.10*exp(-pow((x-.24)*4.2,2.))+.05*exp(-pow((x-.92)*5.,2.)):0.;
  return base+peak+(ridged(vec2(x*(2.4+i*.9)+i*11.3,i*5.))-.55)*amp;
}

vec3 land(vec2 uv){
  vec3 c=sky(uv);
  for(int k=0;k<5;k++){
    float i=float(k);
    float h=height(uv.x,i);
    if(uv.y<h){
      float depth=i/4.;
      vec3 rock=mix(vec3(.50,.28,.42),vec3(.035,.050,.095),pow(depth,.7));
      // slopes that face the sun catch it
      float e=.004;
      float slope=(height(uv.x+e,i)-height(uv.x-e,i))/(2.*e);
      float face=ridged(vec2(uv.x*14.+(h-uv.y)*22.*sign(SUN.x-uv.x),(h-uv.y)*30.+i*9.));
      float lit=smoothstep(.45,.85,face)*exp(-(h-uv.y)*22.)*(1.-depth*.8);
      rock+=vec3(.75,.33,.18)*lit;
      if(k==0){
        float snow=smoothstep(.0,.02,uv.y-(.585+.045*fbm(uv*vec2(26.,9.))-.06*(face-.5)));
        rock=mix(rock,mix(vec3(.50,.46,.70),vec3(1.,.66,.52),smoothstep(.35,.8,face)),snow);
      }
      rock*=.88+.24*fbm(uv*vec2(90.,160.));
      // mist lies in each valley
      float mist=smoothstep(.075,.0,uv.y-mix(.47,HORIZON,depth))*(.55+.45*fbm(vec2(uv.x*6.+i*3.,uv.y*30.)));
      rock=mix(rock,mix(vec3(.93,.55,.46),vec3(.45,.30,.48),depth),mist*(1.-depth*.45));
      c=rock;
    }
  }
  return c;
}

// one spruce: ragged tiers, pointed top
float spruce(vec2 p,float h,float w){
  float t=p.y/h;
  if(t<0.||t>1.) return 0.;
  float tier=fract(t*11.+hash(vec2(h,w))*3.);
  float wid=w*(1.-t)*(.55+.6*(1.-tier))*(.8+.4*noise(vec2(p.y*900.,w*50.)));
  return step(abs(p.x),max(wid,.0012*(1.-t)));
}

float forest(vec2 uv){
  float m=0.;
  for(int k=0;k<34;k++){
    float i=float(k);
    float left=step(i,19.);
    float x=left>.5?-.02+.34*pow(hash(vec2(i,1.)),1.2):1.02-.24*pow(hash(vec2(i,2.)),1.3);
    float edge=left>.5?x/.34:(1.-x)/.24;
    float h=(.045+.16*hash(vec2(i,3.)))*(1.-.62*clamp(edge,0.,1.));
    float ground=HORIZON-.006+.004*hash(vec2(i,4.));
    m=max(m,spruce(uv-vec2(x,ground),h,h*.17));
  }
  float bank=HORIZON+.012*(smoothstep(.36,.0,uv.x)+smoothstep(.74,1.,uv.x))*(.6+fbm(vec2(uv.x*30.,1.)));
  if(uv.y<bank&&uv.y>HORIZON-.008&&(uv.x<.36||uv.x>.74)) m=1.;
  return m;
}

vec3 shore(vec2 uv){
  vec3 c=land(uv);
  c=mix(c,vec3(.012,.024,.040)+.02*fbm(uv*200.),forest(uv));
  // a cabin with its lamp on
  vec2 p=(uv-vec2(.235,HORIZON+.002))*vec2(res.x/res.y,1.);
  if(abs(p.x)<.026&&p.y>0.&&p.y<.022) c=vec3(.11,.045,.035);
  if(p.y>=.022&&p.y<.040-abs(p.x)*.56&&abs(p.x)<.033) c=vec3(.045,.028,.045);
  vec2 w=abs(p-vec2(.008,.011))-vec2(.0065,.006);
  if(max(w.x,w.y)<0.) c=vec3(1.,.74,.30);
  c+=vec3(1.,.55,.18)*.22*exp(-length(p-vec2(.008,.011))*130.);
  return c;
}

vec3 scene(vec2 uv){
  if(uv.y>=HORIZON) return shore(uv);
  float d=HORIZON-uv.y;
  float wave=(noise(vec2(uv.x*14.,pow(d,.55)*170.))-.5)+(noise(vec2(uv.x*55.,pow(d,.6)*420.))-.5)*.5;
  vec2 r=vec2(uv.x+wave*.022*smoothstep(0.,.2,d),HORIZON+d*1.02+wave*.030*smoothstep(0.,.15,d));
  vec3 c=shore(r)*vec3(.78,.76,.86);
  c=mix(c,vec3(.02,.05,.11),smoothstep(.05,.40,d)*.72);
  // the sun's path on the water
  float path=exp(-pow((uv.x-SUN.x)/(.025+d*.28),2.));
  float glint=smoothstep(.62,.93,noise(vec2(uv.x*70./(1.+d*4.),pow(d,.6)*260.)));
  c+=vec3(1.,.66,.30)*path*glint*.85*exp(-d*3.5);
  c+=vec3(.9,.6,.5)*.10*smoothstep(.006,0.,abs(d-.004));
  // foreground stones
  float stone=uv.y-(.075+.07*(ridged(vec2(uv.x*3.+4.,2.))-.5)+.09*smoothstep(.55,0.,uv.x)-.03);
  if(stone<0.){
    float f=fbm(uv*vec2(26.,60.));
    c=vec3(.028,.030,.048)+vec3(.20,.10,.08)*smoothstep(.55,.8,f)*smoothstep(-.03,0.,stone)+.025*fbm(uv*300.);
  }
  return c;
}

void main(){
  vec3 c=vec3(0);
  for(int i=0;i<2;i++)for(int j=0;j<2;j++){
    vec2 o=(vec2(i,j)+.5)/2.-.5;
    c+=scene((gl_FragCoord.xy+o)/res);
  }
  c/=4.;
  c+=(hash(gl_FragCoord.xy)-.5)/90.;
  gl_FragColor=vec4(c,1);
}
