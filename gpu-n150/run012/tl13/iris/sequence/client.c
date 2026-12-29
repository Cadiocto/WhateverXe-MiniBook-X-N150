// SPDX-License-Identifier: MIT
/* Linux CPU-only Iris no-op shim. No readback. */
#include <assert.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl31.h>
#ifdef NDEBUG
#error assertions required
#endif
#include "compute.inc"
static void shader(GLuint prog, GLenum type, const char *code)
{
   GLuint s = glCreateShader(type);
   GLint ok = 0;
   glShaderSource(s,1,&code,NULL);
   glCompileShader(s);
   glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
   assert(s && ok);
   glAttachShader(prog,s);
   glDeleteShader(s);
}
static GLuint program(int compute)
{
   GLuint p = glCreateProgram();
   if (compute)
      shader(p, GL_COMPUTE_SHADER, src);
   else {
      shader(p, GL_VERTEX_SHADER, "#version 310 es\n"
             "void main(){vec2 v=vec2(gl_VertexID & 1,gl_VertexID>>1);"
             " gl_Position=vec4(4.0*v-1.0,0.0,1.0);}");
      shader(p, GL_FRAGMENT_SHADER, "#version 310 es\n"
             "precision highp float; layout(location=0) out vec4 c;"
             "void main(){c=vec4(1.,0.5,0.,1.);}");
   }
   glLinkProgram(p);
   GLint ok = 0;
   glGetProgramiv(p,GL_LINK_STATUS,&ok);
   assert(p && ok && !glGetError());
   return p;
}
int main(void)
{
   int (*finish)(void) = dlsym(RTLD_DEFAULT,"n150_shim_open_finish");
   assert(finish && !finish());
   EGLDisplay d = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,NULL,NULL);
   EGLConfig cfg;
   EGLint n;
   const EGLint attr[] = {EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,
      EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_NONE};
   const EGLint ver[] = {EGL_CONTEXT_MAJOR_VERSION,3,EGL_CONTEXT_MINOR_VERSION,1,EGL_NONE};
   assert(d && eglInitialize(d,NULL,NULL) && eglBindAPI(EGL_OPENGL_ES_API));
   assert(eglChooseConfig(d,attr,&cfg,1,&n) && n == 1);
   EGLContext ctx = eglCreateContext(d,cfg,EGL_NO_CONTEXT,ver);
   assert(ctx && eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,ctx));
   const char *renderer = (const char *)glGetString(GL_RENDERER);
   assert(renderer && !strncmp(renderer,"Mesa Intel(R) ",14));
   fprintf(stderr,"TL13_PAIR RENDERER %s\n",renderer);
   GLuint fbo, rb, buf;
   glGenFramebuffers(1,&fbo);
   glBindFramebuffer(GL_FRAMEBUFFER,fbo);
   glGenRenderbuffers(1,&rb);
   glBindRenderbuffer(GL_RENDERBUFFER,rb);
   glRenderbufferStorage(GL_RENDERBUFFER,GL_RGBA8,32,24);
   glFramebufferRenderbuffer(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_RENDERBUFFER,rb);
   assert(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
   glViewport(0,0,32,24);
   GLuint draw=program(0), compute=program(1);
   glGenBuffers(1,&buf);
   glBindBuffer(GL_SHADER_STORAGE_BUFFER,buf);
   glBufferData(GL_SHADER_STORAGE_BUFFER,12288,NULL,GL_DYNAMIC_COPY);
   glBindBufferRange(GL_SHADER_STORAGE_BUFFER,0,buf,4096,4096);
   assert(!glGetError());
   for (unsigned i=0; i<2; ++i) {
      fprintf(stderr,"TL13_PAIR PHASE %u render\n",i);
      glUseProgram(draw);
      glDrawArrays(GL_TRIANGLES,0,3);
      glFlush();
      assert(!glGetError() && eglGetCurrentContext()==ctx && eglGetCurrentDisplay()==d);
      fprintf(stderr,"TL13_PAIR PHASE %u compute\n",i);
      glUseProgram(compute);
      glDispatchCompute(1,1,1);
      glMemoryBarrier(GL_SHADER_STORAGE_BARRIER_BIT);
      glFlush();
      assert(!glGetError() && eglGetCurrentContext()==ctx && eglGetCurrentDisplay()==d);
   }
   assert(finish() && !finish());
   /* End this disposable process without waiting on unretired no-op fences. */
   fprintf(stderr,"TL13_PAIR END released=1\n");
   return 0;
}
