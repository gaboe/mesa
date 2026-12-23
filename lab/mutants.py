# Usage: mutants.py VARIANT, in the checkout.
import sys, re, subprocess
v = sys.argv[1]
P = 'src/aurora/compiler/agx3_pack_binary.c'
def sub(f, old, new):
    s = open(f).read()
    assert s.count(old) == 1, (f, old, s.count(old))
    open(f, 'w').write(s.replace(old, new))
def interlock():
    sub('src/aurora/compiler/agx_compile.c',
        'if (!first_wait && !(inline_epilog && ctx->any_interlock))', 'if (!first_wait)')
def tail():   # eight samples have no order for several targets again
    sub('src/aurora/compiler/agx_ir.c',
        'agx_fs_inlines_unrolled_epilog(ctx->key) && epilog_samples;',
        'agx_fs_inlines_unrolled_epilog(ctx->key) && epilog_samples && ctx->key->fs.nr_samples != 8;')
def guards():
    s = open(P).read()
    s, n = re.subn(r"       !agx3_colour_pairs_are_kept\(ctx,\s*ctx->agx3_colour_link.colour_classes\)\)", "       false && !agx3_colour_pairs_are_kept(ctx, 0))", s)
    assert n == 1
    open(P, 'w').write(s)
    sub(P, '(enc == AGX_ISA_ENCODING_AGX3B || enc == AGX_ISA_ENCODING_AGX3C) &&\n       ctx->stage == MESA_SHADER_FRAGMENT &&\n       tile_stores_left > 1',
        '(enc == AGX_ISA_ENCODING_AGX3B || ctx->key->dev.emit_agx3d ||\n        (enc == AGX_ISA_ENCODING_AGX3C && ctx->key->fs.nr_samples <= 1)) &&\n       ctx->stage == MESA_SHADER_FRAGMENT &&\n       tile_stores_left > 1')
def order():   # targets that the shader does not write are stored back at the end again
    sub('src/aurora/lib/agx_nir_lower_tilebuffer.c', 'emrt_multisample && !ms_whole_sample', 'false')
def layout(): # the driver of the merge: main part and epilog of one sample, then of the next
    base = '28d188e64c5c1ea8243f690591c9e9e37eda3d49'
    subprocess.check_call(['git', 'fetch', '-q', '--depth', '1', 'origin', base])
    subprocess.check_call(['git', 'checkout', '-q', base, '--', 'src/aurora/vulkan/hk_cmd_draw.c',
                           'src/aurora/vulkan/hk_shader.c', 'src/aurora/vulkan/hk_shader.h'])
for f in {'mut': [interlock], 'mtail': [tail], 'mguard': [guards], 'mtailguard': [tail, guards],
          'mlayout': [layout], 'mlayoutguard': [layout, guards], 'morder': [order], 'morderguard': [order, guards]}[v]:
    f()
