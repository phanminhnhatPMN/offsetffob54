import struct
import json
import re

def dump_esp_data():
    metadata_path = 'global-metadata.dat'
    with open(metadata_path, 'rb') as f:
        data = f.read()

    sanity, version = struct.unpack_from('<II', data, 0)
    header = struct.unpack_from('<58I', data, 0)

    string_offset = header[6]
    string_size = header[7]
    methods_offset = header[14]
    fields_offset = header[20]
    type_defs_offset = header[36]
    type_defs_size = header[37]

    def get_string(raw_idx):
        if raw_idx <= 0:
            return ""
        off = (raw_idx & 0x00FFFFFF) - 7
        if off < 0 or off >= string_size:
            return ""
        str_start = string_offset + off
        end = data.find(b'\x00', str_start)
        if end == -1 or end - str_start > 250:
            return ""
        return data[str_start:end].decode('utf-8', errors='ignore')

    target_keywords = [
        'player', 'character', 'health', 'matrix', 'camera', 'matchmanager', 
        'entity', 'weapon', 'team', 'bone', 'transform', 'visible', 'enemy', 
        'aim', 'actor', 'localplayer', 'hero'
    ]

    typedef_count = type_defs_size // 88
    extracted_data = []

    for i in range(typedef_count):
        typedef_bytes = data[type_defs_offset + i * 88 : type_defs_offset + (i + 1) * 88]
        ints = struct.unpack('<16i8H2I', typedef_bytes)
        name_idx = ints[0]
        ns_idx = ints[1]
        field_start = ints[8]
        method_start = ints[9]
        method_count = ints[16]
        field_count = ints[18]

        class_name = get_string(name_idx)
        ns_name = get_string(ns_idx)

        if not class_name:
            continue

        class_lower = class_name.lower()
        if any(kw in class_lower for kw in target_keywords):
            fields_info = []
            if field_start >= 0:
                for f_idx in range(field_count):
                    f_offset = fields_offset + (field_start + f_idx) * 12
                    chunk = data[f_offset:f_offset+12]
                    if len(chunk) == 12:
                        f_name_idx, f_type_idx, f_token = struct.unpack('<III', chunk)
                        f_name = get_string(f_name_idx)
                        if f_name:
                            fields_info.append(f_name)

            methods_info = []
            if method_start >= 0:
                for m_idx in range(method_count):
                    m_offset = methods_offset + (method_start + m_idx) * 32
                    chunk = data[m_offset:m_offset+4]
                    if len(chunk) == 4:
                        m_name_idx = struct.unpack('<I', chunk)[0]
                        m_name = get_string(m_name_idx)
                        if m_name:
                            methods_info.append(m_name)

            extracted_data.append({
                'class_name': class_name,
                'namespace': ns_name,
                'fields_count': field_count,
                'fields': fields_info,
                'methods_count': method_count,
                'methods': methods_info[:20]
            })

    output_txt = 'esp_offsets_dump.txt'
    with open(output_txt, 'w', encoding='utf-8') as out:
        out.write(f"=== FREE FIRE (iOS/Android IL2CPP v{version}) ESP METADATA EXTRACT ===\n")
        out.write(f"Total ESP-related classes found: {len(extracted_data)}\n\n")
        
        # Sort by relevance
        for item in extracted_data:
            full_name = f"{item['namespace']}.{item['class_name']}" if item['namespace'] else item['class_name']
            out.write(f"[CLASS] {full_name}\n")
            out.write(f"  Field Count: {item['fields_count']}\n")
            for f in item['fields']:
                out.write(f"    ├─ Field: {f}\n")
            out.write(f"  Method Sample ({len(item['methods'])}/{item['methods_count']}):\n")
            for m in item['methods']:
                out.write(f"    ├─ Method: {m}()\n")
            out.write("=" * 70 + "\n\n")

    print(f"[+] Successfully dumped {len(extracted_data)} ESP classes to {output_txt}")

if __name__ == '__main__':
    dump_esp_data()
