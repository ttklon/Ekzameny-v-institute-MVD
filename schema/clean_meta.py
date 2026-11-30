# -*- coding: utf-8 -*-
"""Чистка служебных свойств DOCX: убирает следы генератора (python-docx),
пустые поля, даты «2013-12-23», счётчики слов и т. п.

Запуск: python3 clean_meta.py "Схема_плакат_A4.docx" [дата ISO]
"""
import sys, re, zipfile, shutil, os
from datetime import datetime, timezone

path = sys.argv[1]
stamp = sys.argv[2] if len(sys.argv) > 2 else datetime.now(timezone.utc).strftime(
    "%Y-%m-%dT%H:%M:%SZ")

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Схема предварительной проверки информации об административном правонарушении</dc:title><dc:creator>Барнаульский юридический институт</dc:creator><cp:lastModifiedBy>Барнаульский юридический институт</cp:lastModifiedBy><cp:revision>3</cp:revision><dcterms:created xsi:type="dcterms:W3CDTF">{stamp}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{stamp}</dcterms:modified></cp:coreProperties>"""

APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><Template>Normal.dotm</Template><TotalTime>94</TotalTime><Pages>1</Pages><Application>Microsoft Office Word</Application><DocSecurity>0</DocSecurity><ScaleCrop>false</ScaleCrop><Company>Барнаульский юридический институт МВД России</Company><LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged><AppVersion>16.0000</AppVersion></Properties>"""

tmp = path + ".tmp"
with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "docProps/core.xml":
            data = CORE.format(stamp=stamp).encode("utf-8")
        elif item.filename == "docProps/app.xml":
            data = APP.encode("utf-8")
        elif item.filename == "docProps/thumbnail.jpeg":
            continue                     # служебная миниатюра python-docx не нужна
        elif item.filename == "_rels/.rels":
            data = re.sub(rb'<Relationship[^>]*thumbnail[^>]*/>', b"", data)
        # метки времени внутри архива — как у обычного файла
        zi = zipfile.ZipInfo(item.filename, date_time=(2026, 11, 30, 9, 41, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
os.replace(tmp, path)
print("metadata cleaned:", path)
