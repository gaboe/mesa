#version 450
#extension GL_EXT_demote_to_helper_invocation : require
#ifdef STENCIL
#extension GL_ARB_shader_stencil_export : require
#endif
#ifdef INTERLOCK
#extension GL_ARB_fragment_shader_interlock : require
layout(sample_interlock_ordered) in;
#endif
layout(constant_id = 0) const int TARGETS = 8;
layout(constant_id = 1) const int LAST_COMPS = 4;
layout(constant_id = 2) const int SHAPE = 0;
#ifdef EARLY
layout(early_fragment_tests) in;
#endif
layout(push_constant) uniform Push { vec4 scale; } push;
layout(set = 0, binding = 0) uniform sampler2D image;
layout(set = 0, binding = 1) buffer Seen { uint seen[]; };
layout(set = 0, binding = 2, r32ui) uniform uimage2D img;
layout(location = 0) in vec4 a;
layout(location = 1) in vec2 b;
layout(location = 0) out vec4 o0;
layout(location = 1) out vec4 o1;
layout(location = 2) out vec4 o2;
layout(location = 3) out vec4 o3;
layout(location = 4) out vec4 o4;
layout(location = 5) out vec4 o5;
layout(location = 6) out vec4 o6;
layout(location = 7) out vec4 o7;
#define OUT(n, value)                                                          \
   if (TARGETS > n) {                                                          \
      if (TARGETS > n + 1 || LAST_COMPS == 4) o##n = value;                    \
      else if (LAST_COMPS == 3) o##n.xyz = (value).xyz;                        \
      else if (LAST_COMPS == 2) o##n.xy = (value).xy;                          \
      else o##n.x = (value).x;                                                 \
   }
void main()
{
   vec4 v = a * push.scale + float(gl_SampleID);
   int slot = 2 * (4 * int(gl_FragCoord.x) + gl_SampleID);
   ivec2 px = ivec2(gl_FragCoord.xy);
   bool k = (px.x + gl_SampleID) % 3 == 0;
#ifdef INTERLOCK
   beginInvocationInterlockARB();
   seen[slot]++;
   if (SHAPE == 1) { if (a.x > 0.5) seen[slot + 1] = 7; }
   endInvocationInterlockARB();
#endif
   if (SHAPE == 1) {            /* nested ifs, writes on some paths */
      if (a.x > 0.5) {
         if (a.y > 0.25) { seen[slot] = 1; if (a.z > 0.125) seen[slot + 1] = 2; }
         else { v = v.wzyx; }
      } else seen[slot + 1] = 3;
   } else if (SHAPE == 2) {     /* loop with discard, break and write */
      for (int i = 0; i < int(a.x * 8.0); i++) {
         v = fract(v * 1.5 + 0.1);
         if (v.x > 0.9) break;
         if (v.y > 0.95) discard;
         seen[slot] += i;
      }
   } else if (SHAPE == 3) {     /* demote, then a write lanes must skip */
      if (k) demote;
      seen[slot] = 1;
      v += dFdx(b.xyxy);
   } else if (SHAPE == 4) {     /* store, barrier, store */
      imageStore(img, px, uvec4(slot));
      memoryBarrier();
      seen[slot] = 1;
      memoryBarrierBuffer();
   } else if (SHAPE == 5) {     /* atomics whose result is a colour */
      v.x += float(atomicAdd(seen[slot], 1));
      v.y += float(imageAtomicAdd(img, px, 1));
   } else if (SHAPE == 6) {     /* discard in both arms around writes */
      if (a.x > 0.5) { seen[slot] = 1; if (k) discard; seen[slot + 1] = 1; }
      else { if (a.y > 0.5) discard; seen[slot] = 2; }
   } else if (SHAPE == 7) {     /* early return */
      if (a.x > 0.75) { seen[slot] = 9; v = vec4(1); }
      else { for (int i = 0; i < 100; i++) { if (seen[slot + i] == uint(i)) return; v += 0.5; } }
   } else if (SHAPE == 8) {     /* all samples die, constant kill */
      seen[slot] = 1; if (gl_SampleID == 1) discard;
   } else if (SHAPE == 9) {     /* texture in a divergent loop, then write */
      while (v.x < a.w) { v += texture(image, v.xy + b); }
      seen[slot] = 5;
   }
   else if (SHAPE == 12) {      /* divergent control flow, no side effects */
      if (a.x > 0.5) { for (int i = 0; i < int(a.y * 8.0); i++) v = fract(v * 1.5 + 0.1); }
      else v = v.wzyx;
   }
   OUT(0, v) OUT(1, v.yzwx) OUT(2, v * v) OUT(3, v * b.xyxy)
   OUT(4, v + a) OUT(5, v - a) OUT(6, v.wzyx * a) OUT(7, v * a)
#ifdef DEPTH
   gl_FragDepth = v.x * 0.125;
#endif
#ifdef STENCIL
   gl_FragStencilRefARB = int(v.y);
#endif
#ifdef MASK
   gl_SampleMask[0] = int(b.x * 16.0);
#endif
   if (SHAPE == 10) {           /* a write behind every output */
      seen[slot] = uint(v.x);
   } else if (SHAPE == 11) {    /* a loop of writes behind every output */
      for (int i = 0; i < int(a.x * 4.0); i++) seen[slot + i] = i;
      memoryBarrierBuffer();
   }
}
