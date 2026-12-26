// SPDX-License-Identifier: MIT
// Compile-only declarations for Linux hosts with runtime DSO but no development headers.
#define GL_NO_ERROR 0
#define GL_VERTEX_SHADER 0x8B31
#define GL_FRAGMENT_SHADER 0x8B30
#define GL_COMPILE_STATUS 0x8B81
#define GL_LINK_STATUS 0x8B82
#define GL_TEXTURE0 0x84C0
#define GL_TEXTURE_2D 0x0DE1
#define GL_TEXTURE_WIDTH 0x1000
#define GL_TEXTURE_HEIGHT 0x1001
#define GL_TEXTURE_INTERNAL_FORMAT 0x1003
#define GL_RGBA8 0x8058
#define GL_FRAMEBUFFER 0x8D40
#define GL_COLOR_ATTACHMENT0 0x8CE0
#define GL_FRAMEBUFFER_COMPLETE 0x8CD5
#define GL_DITHER 0x0BD0
#define GL_TRIANGLES 4
extern unsigned glCreateShader(unsigned),glCreateProgram(void),glGetError(void);
extern void glShaderSource(unsigned,int,const char *const *,const int *);
extern void glCompileShader(unsigned),glDeleteShader(unsigned);
extern void glGetShaderiv(unsigned,unsigned,int *),glGetProgramiv(unsigned,unsigned,int *);
extern void glAttachShader(unsigned,unsigned),glLinkProgram(unsigned),glDeleteProgram(unsigned);
extern void glGenFramebuffers(int,unsigned *),glDeleteFramebuffers(int,const unsigned *);
extern int glGetUniformLocation(unsigned,const char *);
extern unsigned char glIsTexture(unsigned);
extern void glBindTexture(unsigned,unsigned),glGetTexLevelParameteriv(unsigned,int,unsigned,int *);
extern void glActiveTexture(unsigned),glBindFramebuffer(unsigned,unsigned);
extern void glFramebufferTexture2D(unsigned,unsigned,unsigned,unsigned,int);
extern unsigned glCheckFramebufferStatus(unsigned);
extern void glDisable(unsigned),glUseProgram(unsigned),glUniform2i(int,int,int);
extern void glViewport(int,int,int,int),glDrawArrays(unsigned,int,int);
#define GL_TEXTURE_IMMUTABLE_FORMAT 0x912F
#define GL_TEXTURE_BASE_LEVEL 0x813C
#define GL_TEXTURE_SWIZZLE_R 0x8E42
#define GL_TEXTURE_SWIZZLE_G 0x8E43
#define GL_TEXTURE_SWIZZLE_B 0x8E44
#define GL_TEXTURE_SWIZZLE_A 0x8E45
#define GL_TRUE 1
#define GL_RED 0x1903
#define GL_GREEN 0x1904
#define GL_BLUE 0x1905
#define GL_ALPHA 0x1906
extern void glGetTexParameteriv(unsigned,unsigned,int *),glTexParameteri(unsigned,unsigned,int);
extern void glBindSampler(unsigned,unsigned);
