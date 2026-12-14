#!/usr/bin/env python3
import os, sys, shutil

def read_bytes(p):
    with open(p, 'rb') as f:
        return f.read()

def write_bytes(p, data):
    with open(p, 'wb') as f:
        f.write(data)

def split_lines(data):
    return data.splitlines(keepends=True)

def line_content(line):
    return line.rstrip(b'\r\n')

def line_ending(line, content):
    return line[len(content):]

def detect_eol(lines):
    for line in lines:
        if line.endswith(b'\r\n'):
            return b'\r\n'
        if line.endswith(b'\n'):
            return b'\n'
    return b'\n'

def replace_in_file_linewise(path, replacements, counters):
    data = read_bytes(path)
    lines = split_lines(data)
    out = []
    for line in lines:
        content = line_content(line)
        ending = line_ending(line, content)
        new_content = content
        for old, new in replacements:
            if old in new_content:
                counters[old] += new_content.count(old)
                new_content = new_content.replace(old, new)
        out.append(new_content + ending)
    write_bytes(path, b''.join(out))

# 1. Move package directory and rename class file
src_pkg = os.path.join('apk', 'java', 'com', 'hackversus', 'port')
dst_pkg = os.path.join('apk', 'java', 'com', 'toukiden', 'port')
os.makedirs(dst_pkg, exist_ok=True)
moved = [n for n in os.listdir(src_pkg) if n.endswith('.java')]
assert moved, 'No .java files in old package'
for n in moved:
    shutil.move(os.path.join(src_pkg, n), os.path.join(dst_pkg, n))
if os.path.isdir(src_pkg):
    assert not os.listdir(src_pkg), 'Old package dir not empty after moving .java files'
    os.rmdir(src_pkg)
old_hv = os.path.join('apk', 'java', 'com', 'hackversus')
if os.path.isdir(old_hv) and not os.listdir(old_hv):
    os.rmdir(old_hv)

old_activity = os.path.join(dst_pkg, 'HackVersusActivity.java')
new_activity = os.path.join(dst_pkg, 'ToukidenActivity.java')
assert os.path.exists(old_activity), f'{old_activity} not found'
os.rename(old_activity, new_activity)

# 4. Replace SDL3 java dir
sdl_src = sys.argv[1]
sdl_dst = os.path.join('apk', 'java', 'org', 'libsdl', 'app')
shutil.rmtree(sdl_dst, ignore_errors=True)
os.makedirs(sdl_dst, exist_ok=True)
sdl_files = [n for n in os.listdir(sdl_src) if n.endswith('.java')]
assert sdl_files, f'No .java files in {sdl_src}'
for n in sdl_files:
    shutil.copy2(os.path.join(sdl_src, n), os.path.join(sdl_dst, n))

apk_java = []
for root, dirs, files in os.walk(os.path.join('apk', 'java')):
    for f in files:
        if f.endswith('.java'):
            apk_java.append(os.path.join(root, f))
manifest = os.path.join('apk', 'AndroidManifest.xml')

package_counters = {b'com.hackversus.port': 0, b'Java_com_hackversus_port_': 0}
activity_counters = {b'HackVersusActivity': 0}
sdl_main_counters = {b'"SDL2", "main"': 0}
strings_counters = {b'.hack//Versus': 0}
main_counters = {b'(char*)"hackversus"': 0, b'/sdcard/PS3': 0}

package_files = apk_java + [manifest, os.path.join('host', 'stubs.cpp'), os.path.join('host', 'main.cpp')]
for p in package_files:
    replace_in_file_linewise(p, [(b'com.hackversus.port', b'com.toukiden.port'),
                                  (b'Java_com_hackversus_port_', b'Java_com_toukiden_port_')], package_counters)

for p in apk_java + [manifest]:
    replace_in_file_linewise(p, [(b'HackVersusActivity', b'ToukidenActivity')], activity_counters)

replace_in_file_linewise(new_activity, [(b'"SDL2", "main"', b'"SDL3", "main"')], sdl_main_counters)
replace_in_file_linewise(os.path.join('apk', 'res', 'values', 'strings.xml'),
                         [(b'.hack//Versus', b'Toukiden')], strings_counters)
replace_in_file_linewise(os.path.join('host', 'main.cpp'),
                         [(b'(char*)"hackversus"', b'(char*)"toukiden"'),
                          (b'/sdcard/PS3', b'/sdcard/Toukiden')], main_counters)

# 7. ps3recomp/CMakeLists.txt Vulkan guest shaders block
cmake_path = os.path.join('ps3recomp', 'CMakeLists.txt')
cmake_data = read_bytes(cmake_path)
cmake_lines = split_lines(cmake_data)
file_eol = detect_eol(cmake_lines)
first_replace = 0
second_replace = 0
prev_content = None
in_vulkan_block = False
cmake_out = []
for line in cmake_lines:
    content = line_content(line)
    ending = line_ending(line, content)
    new_content = content
    if (prev_content == b'if(PS3RECOMP_RSX_VULKAN)' and
        content == b'    if(glslang_FOUND AND TARGET glslang::glslang AND TARGET glslang::SPIRV)'):
        new_content = b'    if(SHADERC_ROOT)'
        first_replace += 1
        in_vulkan_block = True
    elif (in_vulkan_block and
          content == b'        target_link_libraries(ps3recomp_runtime PRIVATE glslang::glslang glslang::SPIRV)'):
        first_new = b'        target_include_directories(ps3recomp_runtime PRIVATE "${SHADERC_ROOT}/include")'
        second_new = b'        target_link_libraries(ps3recomp_runtime PRIVATE "${SHADERC_ROOT}/lib/libshaderc_combined.a")'
        new_content = first_new + file_eol + second_new
        second_replace += 1
        in_vulkan_block = False
    cmake_out.append(new_content + ending)
    prev_content = content
write_bytes(cmake_path, b''.join(cmake_out))

for old, count in package_counters.items():
    assert count > 0, f'{old!r} not found'
for old, count in activity_counters.items():
    assert count > 0, f'{old!r} not found'
for old, count in sdl_main_counters.items():
    assert count > 0, f'{old!r} not found'
for old, count in strings_counters.items():
    assert count > 0, f'{old!r} not found'
for old, count in main_counters.items():
    assert count > 0, f'{old!r} not found'
assert first_replace > 0, 'Vulkan glslang if line not found'
assert second_replace > 0, 'Vulkan target_link_libraries line not found'
