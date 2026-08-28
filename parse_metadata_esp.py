import struct
import os
import re

def parse_il2cpp_metadata(metadata_path):
    with open(metadata_path, 'rb') as f:
        data = f.read()

    sanity, version = struct.unpack_from('<II', data, 0)
    print(f"[*] Sanity: {hex(sanity)}, Metadata Version: {version}")

    header = struct.unpack_from('<58I', data, 0)
    
    string_offset = header[6]
    string_size = header[7]
    methods_offset = header[14]
    fields_offset = header[20]
    type_defs_offset = header[36]
    type_defs_size = header[37]

    print(f"[*] TypeDefs Offset: {hex(type_defs_offset)}, Size: {type_defs_size}")
    print(f"[*] Strings Offset: {hex(string_offset)}, Size: {string_size}")
    print(f"[*] Fields Offset: {hex(fields_offset)}")
    print(f"[*] Methods Offset: {hex(methods_offset)}")

    def get_string(offset):
        if offset < 0 or offset >= string_size:
            return ""
        str_start = string_offset + offset
        end = data.find(b'\x00', str_start)
        if end == -1:
            return ""
        try:
            return data[str_start:end].decode('utf-8', errors='ignore')
        except:
            return ""

    typedef_count = type_defs_size // 88
    print(f"[*] Total Type Definitions: {typedef_count}")

    esp_keywords = [
        'player', 'character', 'health', 'matrix', 'camera', 'match', 'entity', 
        'weapon', 'team', 'bone', 'transform', 'visible', 'enemy', 'aim', 'actor',
        'localplayer', 'hero', 'network'
    ]

    matched_classes = []

    for i in range(typedef_count):
        typedef_bytes = data[type_defs_offset + i * 88 : type_defs_offset + (i + 1) * 88]
        if len(typedef_bytes) < 88:
            break
        
        # Unpack 16 ints (64 bytes) + 8 ushorts (16 bytes) + 2 uints (8 bytes) = 88 bytes
        ints = struct.unpack('<16i8H2I', typedef_bytes)
        name_idx = ints[0]
        ns_idx = ints[1]
        field_start = ints[8]
        method_start = ints[9]
        
        method_count = ints[16]
        property_count = ints[17]
        field_count = ints[18]

        class_name = get_string(name_idx)
        ns_name = get_string(ns_idx)

        if not class_name:
            continue

        class_lower = class_name.lower()
        if any(kw in class_lower for kw in esp_keywords):
            fields_list = []
            for f_idx in range(field_count):
                f_offset = fields_offset + (field_start + f_idx) * 12 # 12 bytes per field def in v31 (nameIndex, typeIndex, token)
                if f_offset + 12 <= len(data):
                    f_name_idx, f_type_idx, f_token = struct.unpack('<III', data[f_offset:f_offset+12])
                    f_name = get_string(f_name_idx)
                    if f_name:
                        fields_list.append(f_name)

            methods_list = []
            for m_idx in range(method_count):
                m_offset = methods_offset + (method_start + m_idx) * 32 # 32 bytes per method def
                if m_offset + 32 <= len(data):
                    m_name_idx = struct.unpack('<I', data[m_offset:m_offset+4])[0]
                    m_name = get_string(m_name_idx)
                    if m_name:
                        methods_list.append(m_name)

            matched_classes.append({
                'namespace': ns_name,
                'name': class_name,
                'fields': fields_list,
                'methods': methods_list[:15]
            })

    print(f"[*] Found {len(matched_classes)} ESP-relevant classes!")
    return matched_classes

if __name__ == '__main__':
    classes = parse_il2cpp_metadata('global-metadata.dat')
    
    output_path = 'esp_metadata_classes.txt'
    with open(output_path, 'w', encoding='utf-8') as out:
        out.write("=== FREE FIRE ESP CLASS & FIELD DUMP FROM METADATA V31 ===\n\n")
        for cls in classes:
            full_name = f"{cls['namespace']}.{cls['name']}" if cls['namespace'] else cls['name']
            out.write(f"Class: {full_name}\n")
            out.write("  Fields:\n")
            for f in cls['fields']:
                out.write(f"    - {f}\n")
            out.write("  Methods (sample):\n")
            for m in cls['methods']:
                out.write(f"    - {m}()\n")
            out.write("-" * 60 + "\n")
            
    print(f"[*] Successfully saved dump to {output_path}")
