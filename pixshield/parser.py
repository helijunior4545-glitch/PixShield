"""Bounded Pix EMV/BR Code parser. CRC is integrity, not identity."""
import re

class PixFormatError(ValueError):
    pass

def crc16(raw: bytes) -> str:
    state = 0xFFFF
    for byte in raw:
        state ^= byte << 8
        for _ in range(8):
            state = ((state << 1) ^ 0x1021) & 0xFFFF if state & 0x8000 else (state << 1) & 0xFFFF
    return f"{state:04X}"

def tlv(tag: str, value: str) -> str:
    n = len(value.encode("utf-8"))
    if n > 99:
        raise PixFormatError("Field too long")
    return f"{tag}{n:02d}{value}"

def parse(data: bytes):
    fields = []
    pos = 0
    while pos < len(data):
        if len(fields) >= 64:
            raise PixFormatError("Excesso de campos")
        if pos + 4 > len(data) or any(c < 48 or c > 57 for c in data[pos:pos+4]):
            raise PixFormatError("Cabeçalho EMV inválido")
        tag = data[pos:pos+2].decode("ascii")
        length = int(data[pos+2:pos+4])
        end = pos + 4 + length
        if end > len(data):
            raise PixFormatError("Comprimento do campo inválido")
        try:
            value = data[pos+4:end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise PixFormatError("UTF-8 inválido") from exc
        fields.append((tag,value))
        pos = end
    return fields

def get(fields, key):
    return next((v for k,v in fields if k==key),None)

def sample():
    account = tlv("00","br.gov.bcb.pix") + tlv("01","exemplo@invalid.test")
    body = "".join([
        tlv("00","01"),tlv("26",account),tlv("52","0000"),tlv("53","986"),
        tlv("54","15.00"),tlv("58","BR"),tlv("59","DEMO PIXSHIELD"),
        tlv("60","SAO PAULO"),tlv("62",tlv("05","***")),"6304"
    ])
    return body + crc16(body.encode())

def inspect(payload: str):
    if not isinstance(payload,str):
        raise PixFormatError("Payload precisa ser texto")
    data = payload.encode("utf-8")
    if not data or len(data) > 2048 or any(b<32 or b==127 for b in data):
        raise PixFormatError("Código vazio, longo demais ou com caracteres inválidos")
    fields = parse(data)
    tags = [k for k,_ in fields]
    if tags.count("63") != 1 or tags[-1] != "63" or not re.fullmatch("[0-9A-Fa-f]{4}",get(fields,"63") or ""):
        raise PixFormatError("CRC 63 ausente, duplicado ou malformado")
    accounts = []
    for tag,value in fields:
        if 26 <= int(tag) <= 51:
            nested = parse(value.encode("utf-8"))
            if get(nested,"00") == "br.gov.bcb.pix":
                accounts.append(nested)
    return {
        "tags": tags,
        "details": {
            "amount":get(fields,"54"),"merchant_name":get(fields,"59"),
            "merchant_city":get(fields,"60"),"country":get(fields,"58"),
            "currency":get(fields,"53"),"crc_valid":get(fields,"63").upper()==crc16(data[:-4]),
            "pix_account_count":len(accounts),
            "pix_key_present":any(get(a,"01") for a in accounts),
            "dynamic_url_present":any(get(a,"25") for a in accounts),
        },
    }
