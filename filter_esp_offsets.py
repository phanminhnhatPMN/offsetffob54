import re
import os

def filter_dump():
    dump_path = 'dump.cs'
    if not os.path.exists(dump_path):
        print(f"[-] {dump_path} not found!")
        return

    print(f"[*] Reading and filtering {dump_path}...")

    # Keywords to match class names or namespaces
    target_keywords = [
        'player', 'character', 'health', 'matrix', 'camera', 'position', 
        'transform', 'bone', 'entity', 'team', 'localplayer', 'hero', 
        'matchmanager', 'visib', 'weapon', 'aim'
    ]

    output_cs_path = 'esp_filtered_offsets.cs'
    output_h_path = 'esp_filtered_offsets.h'
    output_summary_path = 'esp_offsets_summary.txt'

    classes_matched = 0
    in_target_class = False
    current_class_lines = []
    current_class_name = ""

    parsed_classes = []

    with open(dump_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            # Check for class / struct / interface header
            class_match = re.search(r'(public|private|protected|internal)?\s*(class|struct)\s+([A-Za-z0-9_<>]*)', line)
            if class_match:
                # If we were previously in a target class, save it
                if in_target_class and current_class_lines:
                    parsed_classes.append({
                        'name': current_class_name,
                        'lines': current_class_lines
                    })
                    classes_matched += 1

                class_name = class_match.group(3)
                class_name_lower = class_name.lower()

                if any(kw in class_name_lower for kw in target_keywords):
                    in_target_class = True
                    current_class_name = class_name
                    current_class_lines = [line]
                else:
                    in_target_class = False
                    current_class_lines = []
                    current_class_name = ""
            else:
                if in_target_class:
                    current_class_lines.append(line)

        # Save last class if matched
        if in_target_class and current_class_lines:
            parsed_classes.append({
                'name': current_class_name,
                'lines': current_class_lines
            })
            classes_matched += 1

    print(f"[+] Total relevant classes matched: {len(parsed_classes)}")

    # 1. Write filtered C# dump
    with open(output_cs_path, 'w', encoding='utf-8') as out_cs:
        out_cs.write("// ========================================================\n")
        out_cs.write("// FREE FIRE ESP FILTERED OFFSETS (Position/Matrix/Player/Health)\n")
        out_cs.write(f"// Total Classes Extracted: {len(parsed_classes)}\n")
        out_cs.write("// ========================================================\n\n")
        for cls in parsed_classes:
            out_cs.writelines(cls['lines'])
            out_cs.write("\n\n")

    # 2. Write C++ Header & Summary Text
    with open(output_h_path, 'w', encoding='utf-8') as out_h, open(output_summary_path, 'w', encoding='utf-8') as out_sum:
        out_h.write("#ifndef FREEFIRE_ESP_OFFSETS_H\n#define FREEFIRE_ESP_OFFSETS_H\n\n")
        out_h.write("// Auto-generated Free Fire ESP Offsets Header\n\n")

        out_sum.write("=== FREE FIRE ESP OFFSETS SUMMARY TABLE ===\n\n")

        for cls in parsed_classes:
            cls_name = cls['name']
            out_h.write(f"namespace Offsets_{cls_name} {{\n")
            out_sum.write(f"[CLASS] {cls_name}\n")

            fields_found = False
            for line in cls['lines']:
                # Field with offset: e.g. "private float panX; // 0x20"
                field_match = re.search(r'([A-Za-z0-9_<>[\]]+)\s+([A-Za-z0-9_]+);\s*//\s*(0x[0-9A-Fa-f]+)', line)
                if field_match:
                    f_type = field_match.group(1)
                    f_name = field_match.group(2)
                    f_offset = field_match.group(3)
                    
                    out_h.write(f"    constexpr uintptr_t {f_name} = {f_offset}; // {f_type}\n")
                    out_sum.write(f"  ├─ Field: {f_name:<30} Offset: {f_offset:<10} Type: {f_type}\n")
                    fields_found = True

                # Method RVA: e.g. "// RVA: 0x155A67C Offset: 0x155A67C"
                rva_match = re.search(r'//\s*RVA:\s*(0x[0-9A-Fa-f]+)', line)
                if rva_match:
                    rva_val = rva_match.group(1)
                    # Next lines will have method name
                    pass

            out_h.write("}\n\n")
            out_sum.write("=" * 60 + "\n\n")

        out_h.write("#endif // FREEFIRE_ESP_OFFSETS_H\n")

    print(f"[+] Saved C# dump to {output_cs_path}")
    print(f"[+] Saved C++ Header to {output_h_path}")
    print(f"[+] Saved Summary Table to {output_summary_path}")

if __name__ == '__main__':
    filter_dump()
