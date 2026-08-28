import re
import os

cs_file = r'd:\hackgame\offsetffios\esp_filtered_offsets.cs'
out_h_file = r'd:\hackgame\offsetffios\esp_core_offsets.h'
out_txt_file = r'd:\hackgame\offsetffios\esp_core_offsets_summary.txt'

# Read C# dump
with open(cs_file, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

classes = []
current_class = None

for line in lines:
    # Match class header
    class_match = re.search(r'(public|internal|private)\s+(class|struct)\s+([A-Za-z0-9_.]+)', line)
    if class_match:
        class_name = class_match.group(3)
        current_class = {
            'name': class_name,
            'header': line.strip(),
            'fields': []
        }
        classes.append(current_class)
        continue
    
    if current_class:
        # Match fields with offset
        field_match = re.search(r'^\s*(.*?)\s+([A-Za-z0-9_]+);\s*//\s*(0x[0-9A-Fa-f]+)', line)
        if field_match:
            type_str = field_match.group(1).strip()
            field_name = field_match.group(2).strip()
            offset_str = field_match.group(3).strip()
            current_class['fields'].append({
                'name': field_name,
                'type': type_str,
                'offset': offset_str
            })

# Filter classes relevant to ESP
filtered_classes = []
for c in classes:
    name = c['name']
    if len(c['fields']) > 0:
        if any(kw.lower() in name.lower() for kw in ['camera', 'player', 'match', 'transform', 'actor', 'localplayer', 'avatar']) or \
           any(any(fkw.lower() in f['name'].lower() for fkw in ['hp', 'health', 'pos', 'matrix', 'team', 'bone', 'transform', 'cam']) for f in c['fields']):
            filtered_classes.append(c)

print(f"Extracted {len(filtered_classes)} core ESP classes out of {len(classes)} total classes.")

# Write C++ Header file
with open(out_h_file, 'w', encoding='utf-8') as f:
    f.write("// ========================================================\n")
    f.write("// FREE FIRE OB54 - ESSENTIAL CORE ESP OFFSETS HEADER\n")
    f.write(f"// Extracted {len(filtered_classes)} Core ESP Classes & Offsets\n")
    f.write("// ========================================================\n\n")
    f.write("#ifndef ESP_CORE_OFFSETS_H\n")
    f.write("#define ESP_CORE_OFFSETS_H\n\n")
    f.write("#include <cstdint>\n\n")
    f.write("namespace Offsets {\n\n")

    for c in filtered_classes:
        clean_class_name = c['name'].replace('.', '_').replace('<', '_').replace('>', '_')
        f.write(f"    // Class: {c['name']}\n")
        f.write(f"    namespace {clean_class_name} {{\n")
        for fld in c['fields']:
            safe_name = fld['name'].replace('<', '_').replace('>', '_')
            f.write(f"        constexpr uintptr_t {safe_name} = {fld['offset']}; // Type: {fld['type']}\n")
        f.write("    }\n\n")

    f.write("} // namespace Offsets\n\n")
    f.write("#endif // ESP_CORE_OFFSETS_H\n")

# Write Clean Summary TXT file
with open(out_txt_file, 'w', encoding='utf-8') as f:
    f.write("=== FREE FIRE OB54 ESSENTIAL CORE ESP OFFSETS ===\n\n")
    for c in filtered_classes:
        f.write(f"[CLASS] {c['name']}\n")
        for fld in c['fields']:
            f.write(f"  ├─ Field: {fld['name']:<30} Offset: {fld['offset']:<10} Type: {fld['type']}\n")
        f.write("============================================================\n\n")

print("Finished generating esp_core_offsets.h and esp_core_offsets_summary.txt")
