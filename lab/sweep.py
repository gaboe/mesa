# Lab only: compile random M5 epilogs, one per process. Usage of the patched test: sweep SEED COUNT
p='src/aurora/vulkan/tests/test-hk-spilled-blend-order.c'; s=open(p).read()
o='   const struct agx_fs_epilog_key key = epilog_key(chip, d, tib);\n'; assert s.count(o)==1
s=s.replace(o,'   struct agx_fs_epilog_key key = epilog_key(chip, d, tib);\n   if (sweep_key)\n      sweep_key(&key, d->samples);\n')
o='static bool\ncompile_epilog('; assert s.count(o)==1
s=s.replace(o,'static void (*sweep_key)(struct agx_fs_epilog_key *key, unsigned samples);\nstatic unsigned sweep_a2c, sweep_api, sweep_late, sweep_mask;\nstatic void\nsweep_apply(struct agx_fs_epilog_key *key, unsigned samples)\n{\n   key->blend.alpha_to_coverage = sweep_a2c;\n   if (sweep_api) {\n      key->defer_api_sample_mask = true;\n      key->api_sample_mask = sweep_mask;\n   }\n   key->link.sample_mask_after_force_early = sweep_late;\n}\n\n'+o)
i=s.index('int\nmain(')
s=s[:i]+'''#include <sys/wait.h>
#include <unistd.h>
static void
sweep(unsigned seed, unsigned count, enum agx_chip chip)
{
   static const enum pipe_format f[] = {
      PIPE_FORMAT_R8G8B8A8_UNORM, PIPE_FORMAT_R16G16B16A16_FLOAT, PIPE_FORMAT_R32G32B32A32_FLOAT,
      PIPE_FORMAT_R32G32_FLOAT, PIPE_FORMAT_R8_UNORM, PIPE_FORMAT_R16_FLOAT,
      PIPE_FORMAT_R10G10B10A2_UNORM, PIPE_FORMAT_R11G11B10_FLOAT, PIPE_FORMAT_R8G8B8A8_SRGB, PIPE_FORMAT_R32_FLOAT};
   srand(seed);
   sweep_key = sweep_apply;
   for (unsigned i = 0; i < count; ++i) {
      enum pipe_format rts[8] = {PIPE_FORMAT_NONE};
      const unsigned n = 1 + rand() % 8, samples = 1u << (rand() % (agx_chip_g17_m5(chip) ? 4 : 3));
      const enum pipe_format main_f = f[rand() % ARRAY_SIZE(f)];
      const bool mixed = rand() % 3 == 0;
      for (unsigned rt = 0; rt < 8; ++rt) {
         const enum pipe_format r = f[rand() % ARRAY_SIZE(f)];
         const bool hole = rand() % 12 == 0;
         rts[rt] = rt >= n || hole ? PIPE_FORMAT_NONE : mixed ? r : main_f;
      }
      struct draw d = {.name = "sweep", .samples = samples};
      d.written = rand() & BITFIELD_MASK(n);
      if (rand() % 2 || !d.written) d.written = BITFIELD_MASK(n);
      const unsigned masked = rand();
      d.masked = rand() % 3 ? 0 : masked & d.written;
      d.blend = rand() % 2;
      d.write_z = rand() % 3 == 0;
      d.write_s = rand() % 4 == 0;
      d.sample_shading = rand() % 4 == 0 && samples > 1;
      sweep_a2c = rand() % 4 == 0 && samples > 1;
      sweep_api = rand() % 4 == 0;
      sweep_mask = rand() & BITFIELD_MASK(samples);
      sweep_late = rand() % 6 == 0 && !d.sample_shading;
      const bool layered = rand() % 4 == 0;
      fflush(stdout);
      const pid_t pid = fork();
      if (!pid) {
         const struct agx_tilebuffer_layout tib = layout_for(chip, rts, 8, samples, layered);
         unsigned resident = 0;
         for (unsigned rt = 0; rt < 8; ++rt) resident += rts[rt] != PIPE_FORMAT_NONE && !tib.spilled[rt];
         struct agx_shader_part part;
         const bool ok = compile_epilog(chip, &d, &tib, &part);
         printf("SWEEP %u:%u s%u n%u r%u w%x k%x b%u z%u s%u ss%u a2c%u api%u:%x late%u lay%u f%u%s | %s %d %s\\n",
                seed, i, samples, n, resident, d.written, d.masked, d.blend, d.write_z, d.write_s, d.sample_shading,
                sweep_a2c, sweep_api, sweep_mask, sweep_late, layered, (unsigned)main_f, mixed ? "+" : "",
                ok ? "OK" : "REFUSED", ok ? (int)part.info.agx3_colour_link.colour_classes : -1,
                ok ? "" : agx_last_compile_refusal());
         fflush(stdout);
         _exit(0);
      }
      int status;
      waitpid(pid, &status, 0);
      if (status) printf("SWEEP %u:%u | CRASH %x\\n", seed, i, status);
   }
}

int
main(int argc, char **argv)
{
   if (argc > 3 && !strcmp(argv[1], "sweep")) {
      glsl_type_singleton_init_or_ref();
      sweep(atoi(argv[2]), atoi(argv[3]), argc > 4 && !strcmp(argv[4], "g17p") ? AGX_CHIP_G17P : AGX_CHIP_G17S);
      return 0;
   }
'''+s[s.index('{\n',i)+2:]
open(p,'w').write(s)
