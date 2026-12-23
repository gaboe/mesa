# Report M5 multisample draws whose program stores colour in the tile but names no class pair.
p='src/aurora/compiler/agx3_pack_binary.c'; s=open(p).read()
a='                           ? BITFIELD_BIT(g17p_lone_pair)\n                           : 0);\n'; assert s.count(a)==1
s=s.replace(a,a+'''   if (enc == AGX_ISA_ENCODING_AGX3C && !ctx->key->dev.emit_agx3d &&
       ctx->stage == MESA_SHADER_FRAGMENT && !ctx->is_preamble &&
       !ctx->key->fs.ignore_tib_dependencies && ctx->key->fs.nr_samples > 1 &&
       tile_stores_left) {
      unsigned want = 0;
      agx_foreach_instr_global(ctx, T) {
         if (T->op != AGX_OPCODE_LD_TILE && T->op != AGX_OPCODE_ST_TILE)
            continue;
         const BITSET_WORD *tp = ctx->key->g17p_tile_partitions;
         unsigned ord = T->colour_target;
         if (!__bitset_is_empty(tp, BITSET_WORDS(AGX_G17P_MAX_BYTES_PER_SAMPLE))) {
            ord = 0;
            for (unsigned o = 0; o < T->pixel_offset; ++o)
               ord += BITSET_TEST(tp, o) ? 1 : 0;
         }
         want |= BITFIELD_BIT(agx3_g17p_mrt_class_pair(ord));
      }
      fprintf(stderr, "PACK want=%u classes=%u secondary=%u stores=%u loads=%u blocks=%u emrt=%u line=%u\\n", want,
              ctx->agx3_colour_link.colour_classes, ctx->key->secondary,
              tile_stores_left, tile_loads_left, list_length(&ctx->blocks),
              ctx->key->g17p_emrt, g17p_mrt.refused_line);
   }
''')
open(p,'w').write(s)
p='src/aurora/vulkan/hk_cmd_draw.c'; s=open(p).read()
import os
f='inline_sample_shading' if 'info.fs.inline_sample_shading' in s else 'm5_inline_sample_shading'
if os.environ['VARIANT']=='u8':
   o='   key.fs.unrolled_samples = unrolled_samples;\n'; assert s.count(o)==1
   s=s.replace(o,'   key.fs.unrolled_samples = required;\n')
a='      fields.no_color_writes = linked->b.g17p_colour_classes == 0;\n'; assert s.count(a)==2
s=s.replace(a,a+'''      fprintf(stderr, "DRAW classes=%u inline=%u\\n", linked->b.g17p_colour_classes,
              fs->info.fs.'''+f+''');
''')
open(p,'w').write(s)
# Print every linked program with the pairs that the state loader keeps.
p='src/aurora/lib/agx_linker.c'; s=open(p).read()
o='''   if ((agx_get_compiler_debug() & AGX_DBG_SHADERS) &&
       agx_chip_agx3_path(dev->chip)) {
      fprintf(stderr, "AGX3 linked: fragment=%u size=%zu hex=", fragment, size);
'''
assert s.count(o)==1
s=s.replace(o,'''   if (agx_chip_agx3_path(dev->chip) && getenv("LAB_LINKED")) {
      fprintf(stderr, "\\nLINKED %u %u ", fragment, (unsigned)linked->g17p_colour_classes);
''')
open(p,'w').write(s)
# The unit test's decoder and path walker, on programs from stdin: "TAG KEPT HEX".
p='src/aurora/vulkan/tests/test-hk-spilled-blend-order.c'; s=open(p).read()
i=s.index('int\nmain(void)\n{\n')
s=s[:i]+'''static void
walk(const char *tag, unsigned kept, const uint8_t *code, size_t size)
{
   unsigned classes = 0, loads = 0, stores = 0, depths = 0;
   for (unsigned pair = 0; pair < 3; ++pair)
      classes |= kept & BITFIELD_BIT(pair) ? PAIR0 << (2 * pair) : 0;
   const unsigned before = failures;
   const struct order o = check_order("walk", tag, AGX_CHIP_G17S, code, size,
      (struct expect){.kept = kept, .load_classes = classes, .tile_classes = classes});
   printf("%s kept=0x%x size=%zu %s |", tag, classes, size,
          failures == before ? "HELD" : "FAIL");
   for (size_t at = 0; at < size;) {
      enum event e;
      unsigned c;
      const unsigned n = decode(AGX_ISA_ENCODING_AGX3C, false, code + at, size - at, &e, &c);
      if (!n)
         break;
      if (e == EVENT_TILE_LOAD) loads++;
      else if (e == EVENT_TILE_STORE) stores++;
      else if (e == EVENT_DEPTH) depths++;
      if (e == EVENT_WAIT || e == EVENT_RELEASE || e == EVENT_END) {
         if (depths) printf(" depth*%u", depths);
         if (loads || stores) printf(" load*%u+store*%u", loads, stores);
         loads = stores = depths = 0;
         if (e != EVENT_END) printf(" %s:0x%x", e == EVENT_WAIT ? "wait" : "release", c);
         else { printf(" end"); break; }
      }
      at += n;
   }
   printf("; ifs=%u\\n", o.branches);
}

int
main(int argc, char **argv)
{
   if (argc > 1) {
      static char line[4 << 20], hex[4 << 20];
      static uint8_t code[2 << 20];
      while (fgets(line, sizeof(line), stdin)) {
         char tag[128];
         unsigned kept;
         if (sscanf(line, "%127s %u %s", tag, &kept, hex) != 3)
            continue;
         size_t n = strlen(hex) / 2;
         for (size_t i = 0; i < n; ++i) {
            unsigned v;
            sscanf(hex + 2 * i, "%2x", &v);
            code[i] = v;
         }
         walk(tag, kept, code, n);
      }
      return 0;
   }
'''+s[i+len('int\nmain(void)\n{\n'):]
open(p,'w').write(s)
