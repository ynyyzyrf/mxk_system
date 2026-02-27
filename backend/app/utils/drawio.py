import base64
import zlib
import urllib.parse
import re
from xml.dom import minidom
import xml.etree.ElementTree as ET

def decode_drawio_xml(compressed_data: str) -> str:
    """
    解碼並解壓 draw.io 的數據內容
    """
    try:
        # 1. Base64 解碼
        decoded_data = base64.b64decode(compressed_data)
        # 2. Deflate 解壓 (wbits=-15 表示 raw deflate，不含 zlib 頭)
        decompressed_data = zlib.decompress(decoded_data, -15)
        # 3. URL 解碼
        return urllib.parse.unquote(decompressed_data.decode('utf-8'))
    except Exception as e:
        print(f"Error decoding draw.io XML: {e}")
        return compressed_data

def encode_drawio_xml(raw_xml: str) -> str:
    """
    將原始 XML 編碼回 draw.io 格式
    """
    try:
        # 1. URL 編碼
        quoted_data = urllib.parse.quote(raw_xml, safe='~()*!.\'')
        # 2. Deflate 壓縮
        compressor = zlib.compressobj(zlib.Z_DEFAULT_COMPRESSION, zlib.DEFLATED, -15)
        compressed_data = compressor.compress(quoted_data.encode('utf-8'))
        compressed_data += compressor.flush()
        # 3. Base64 編碼
        return base64.b64encode(compressed_data).decode('utf-8')
    except Exception as e:
        print(f"Error encoding draw.io XML: {e}")
        return raw_xml

def extract_raw_xml(mxfile_xml: str) -> str:
    """
    從 mxfile 中提取原始 XML
    """
    try:
        if not mxfile_xml or not mxfile_xml.startswith('<mxfile'):
            return mxfile_xml
            
        root = ET.fromstring(mxfile_xml)
        diagram = root.find('diagram')
        if diagram is not None and diagram.text:
            return decode_drawio_xml(diagram.text)
        return mxfile_xml
    except Exception as e:
        print(f"Error extracting raw XML: {e}")
        return mxfile_xml

def wrap_in_mxfile(raw_xml: str) -> str:
    """
    將原始 XML 重新封裝進 mxfile 結構
    """
    try:
        encoded = encode_drawio_xml(raw_xml)
        return f'<mxfile><diagram>{encoded}</diagram></mxfile>'
    except Exception as e:
        print(f"Error wrapping in mxfile: {e}")
        return raw_xml

def fill_template(xml_content: str, data_map: dict) -> str:
    """
    替換 XML 中的 %fieldName% 佔位符
    """
    if not xml_content:
        return xml_content
        
    def replace_placeholder(match):
        field_name = match.group(1)
        # 獲取值，如果不存在則保持原樣
        val = data_map.get(field_name, f"%{field_name}%")
        # XML 轉義
        if isinstance(val, str):
            val = val.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&apos;')
        return str(val)

    # 匹配 %fieldName%
    return re.sub(r'%([^%]+)%', replace_placeholder, xml_content)
