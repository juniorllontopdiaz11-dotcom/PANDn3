import sys

def to_crlf_bytes(s):
    return s.replace('\n', '\r\n').encode('utf-8')

PAIRS = [
    (to_crlf_bytes("""#include <glslang/Public/ShaderLang.h>
#include <glslang/Public/ResourceLimits.h>
#include <glslang/SPIRV/GlslangToSpv.h>
"""), to_crlf_bytes("""#include <shaderc/shaderc.h>
""")),

    (to_crlf_bytes("""bool glslang_ready()
{
    static bool inited = false;
    if (!inited) {
        if (!glslang::InitializeProcess()) return false;
        inited = true;
    }
    return true;
}
"""), b""),

    (to_crlf_bytes("""    if (!glslang_ready()) {
        put_log(log, log_size, "glslang::InitializeProcess failed", nullptr);
        return -1;
    }

"""), b""),

    (to_crlf_bytes("""void put_log(char* log, u32 log_size, const char* what, const char* detail)
"""), to_crlf_bytes("""enum EShLanguage { EShLangVertex, EShLangFragment, EShLangCompute };

void put_log(char* log, u32 log_size, const char* what, const char* detail)
""")),

    (to_crlf_bytes("""    const EShMessages msgs =
        (EShMessages)(EShMsgSpvRules | EShMsgVulkanRules | EShMsgReadHlsl);

    glslang::TShader shader(lang);
"""), b""),

    (to_crlf_bytes("""    const char* strings[1] = { text.c_str() };
    shader.setStrings(strings, 1);
    shader.setEnvInput(glslang::EShSourceHlsl, lang, glslang::EShClientVulkan, 100);
    shader.setEnvClient(glslang::EShClientVulkan, glslang::EShTargetVulkan_1_0);
    shader.setEnvTarget(glslang::EShTargetSpv, glslang::EShTargetSpv_1_0);
    /* SPIR-V FragCoord.w is 1/w (FXC's SV_POSITION.w is w): tells the FP
     * decompiler's _rsx_inv_w helper which one it gets. */
    shader.setPreamble("#define RSX_FRAGCOORD_W_IS_RCP 1\\n");
    shader.setEntryPoint("main");
    shader.setAutoMapBindings(true);
    shader.setAutoMapLocations(true);
    shader.setShiftBinding(glslang::EResTexture, RSX_SPIRV_TEXTURE_BINDING);
    shader.setShiftBinding(glslang::EResSampler, RSX_SPIRV_SAMPLER_BINDING);
    if (lang == EShLangVertex) shader.setInvertY(true);

    if (!shader.parse(GetDefaultResources(), 100, false, msgs)) {
        put_log(log, log_size, "HLSL parse", shader.getInfoLog());
        return -1;
    }
    glslang::TProgram program;
    program.addShader(&shader);
    if (!program.link(msgs)) {
        put_log(log, log_size, "HLSL link", program.getInfoLog());
        return -1;
    }
    if (!program.mapIO()) {
        put_log(log, log_size, "HLSL io map", program.getInfoLog());
        return -1;
    }

    spv::SpvBuildLogger logger;
    glslang::SpvOptions opts;
    opts.disableOptimizer = false;     /* run the HLSL legalization passes */
    glslang::GlslangToSpv(*program.getIntermediate(lang), spirv, &logger, &opts);
    if (spirv.empty()) {
        put_log(log, log_size, "SPIR-V generation", logger.getAllMessages().c_str());
        return -1;
    }
    return 0;
"""), to_crlf_bytes("""    static shaderc_compiler_t compiler = shaderc_compiler_initialize();
    const shaderc_shader_kind shader_kind = (lang == EShLangVertex) ? shaderc_vertex_shader
                                            : (lang == EShLangCompute) ? shaderc_compute_shader
                                                                       : shaderc_fragment_shader;
    shaderc_compile_options_t options = shaderc_compile_options_initialize();
    shaderc_compile_options_set_source_language(options, shaderc_source_language_hlsl);
    shaderc_compile_options_set_target_env(options, shaderc_target_env_vulkan,
                                           shaderc_env_version_vulkan_1_0);
    shaderc_compile_options_set_target_spirv(options, shaderc_spirv_version_1_0);
    shaderc_compile_options_set_auto_bind_uniforms(options, true);
    shaderc_compile_options_set_auto_map_locations(options, true);
    shaderc_compile_options_set_binding_base(options, shaderc_uniform_kind_texture,
                                             RSX_SPIRV_TEXTURE_BINDING);
    shaderc_compile_options_set_binding_base(options, shaderc_uniform_kind_sampler,
                                             RSX_SPIRV_SAMPLER_BINDING);
    if (lang == EShLangVertex) shaderc_compile_options_set_invert_y(options, true);
    shaderc_compile_options_add_macro_definition(options, "RSX_FRAGCOORD_W_IS_RCP", 22,
                                                 "1", 1);

    shaderc_compilation_result_t result = shaderc_compile_into_spv(
        compiler, text.c_str(), text.size(), shader_kind, "guest.hlsl", "main", options);
    shaderc_compile_options_release(options);

    if (shaderc_result_get_status(result) != shaderc_compilation_status_success) {
        put_log(log, log_size, "HLSL compile", shaderc_result_get_error_message(result));
        shaderc_result_release(result);
        return -1;
    }

    const size_t word_count = shaderc_result_get_num_bytes(result) / sizeof(unsigned int);
    if (word_count == 0) {
        put_log(log, log_size, "SPIR-V generation", nullptr);
        shaderc_result_release(result);
        return -1;
    }
    const unsigned int* words = static_cast<const unsigned int*>(
        static_cast<const void*>(shaderc_result_get_bytes(result)));
    spirv.assign(words, words + word_count);
    shaderc_result_release(result);
    return 0;
""")),
]

def main(path):
    with open(path, 'rb') as f:
        data = f.read()

    for old, new in PAIRS:
        n = data.count(old)
        if n != 1:
            raise SystemExit(f"expected exactly one occurrence, got {n}: {old!r}")

    for old, new in PAIRS:
        data = data.replace(old, new, 1)

    with open(path, 'wb') as f:
        f.write(data)

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit("usage: apply_shaderc.py FILE")
    main(sys.argv[1])
