#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HWT source repacker for Theme Studio; Python 3.8+, standard library only."""
import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

LIMIT = 256 * 1024 * 1024
INNER = 'com.huawei.watchface'
CONFIG = 'watchface/watch_face_config.xml'
INFO = 'watchface/watch_face_info.xml'


def read_archive(source):
    result = {}
    with zipfile.ZipFile(source) as z:
        if sum(i.file_size for i in z.infolist()) > LIMIT:
            raise ValueError('Arsiv boyutu guvenlik sinirini asiyor.')
        for i in z.infolist():
            name = i.filename.replace('\\', '/')
            p = PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts or ':' in name or not name:
                raise ValueError('Gecersiz arsiv yolu: ' + name)
            if name in result:
                raise ValueError('Tekrarlanan arsiv girdisi: ' + name)
            if i.flag_bits & 1:
                raise ValueError('Sifreli arsiv desteklenmiyor: ' + name)
            result[name] = z.read(i)  # also verifies CRC
    return result


def pack(entries):
    """Write portable ZIP, with ordinary directory records and no ZIP64."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', allowZip64=False, compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        made = set()
        def add_dir(name):
            if name not in made:
                item = zipfile.ZipInfo(name)
                item.create_system = 0
                item.external_attr = 0x10
                z.writestr(item, b'', compress_type=zipfile.ZIP_STORED)
                made.add(name)
        for name, data in entries.items():
            parts = name.rstrip('/').split('/')
            for n in range(1, len(parts)):
                add_dir('/'.join(parts[:n]) + '/')
            if name.endswith('/'):
                add_dir(name)
                continue
            item = zipfile.ZipInfo(name)
            item.create_system = 0
            item.external_attr = 0x20
            z.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return out.getvalue()


def files_only(entries):
    return {k: v for k, v in entries.items() if not k.endswith('/')}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect(outer, inner):
    for key in ('description.xml', 'preview/cover.jpg'):
        if key not in outer:
            raise ValueError('Dis pakette eksik: ' + key)
    for key in (CONFIG, INFO):
        if key not in inner:
            raise ValueError('Duzenlenebilir XML kaynaklari eksik: ' + key)
    desc = ET.fromstring(outer['description.xml'])
    config = ET.fromstring(inner[CONFIG])
    ET.fromstring(inner[INFO])
    if config.tag != 'watchface':
        raise ValueError('Desteklenmeyen XML kok etiketi: ' + config.tag)
    res = {k.removeprefix('watchface/res/') if hasattr(k, 'removeprefix') else k[len('watchface/res/'):]: v
           for k,v in inner.items() if k.startswith('watchface/res/') and not k.endswith('/')}
    if not res:
        raise ValueError('Duzenlenebilir gorsel kaynaklari yok.')
    refs = set()
    for element in config.iter():
        for value in element.attrib.values():
            refs.update(re.findall(r'[\w.-]+\.(?:png|jpe?g|bmp|webp|gif|mp4)', value, re.I))
    missing = sorted(refs - set(res) - {PurePosixPath(k).name for k in res})
    if missing:
        raise ValueError('Eksik XML kaynaklari: ' + ', '.join(missing))
    design = sorted(prefix + k for prefix, entries in [('outer:', outer), ('inner:', inner)]
                    for k in entries if '.design' in k.split('/') or PurePosixPath(k).name in ('model.json', '.projectInfo'))
    return {'title': desc.findtext('title'), 'screen': desc.findtext('screen'),
            'version': desc.findtext('version'), 'resource_count': len(res),
            'png_count': sum(k.lower().endswith('.png') for k in res),
            'layer_count': sum(1 for _ in config.iter('layer')),
            'image_references': len(refs), 'missing_references': missing,
            'design_entries': design, 'has_model_json': any(k.endswith('/model.json') or k.endswith(':model.json') for k in design),
            'config_sha256': digest(inner[CONFIG]), 'info_sha256': digest(inner[INFO])}


def is_compiled(name):
    # Only the known compiled watchface payload, not arbitrary BIN resources.
    return name in ('watchface.bin', 'watchface/watchface.bin')


def next_path(path):
    if not path.exists():
        return path
    for n in range(2, 10000):
        candidate = path.with_name(f'{path.stem} ({n}){path.suffix}')
        if not candidate.exists():
            return candidate
    raise OSError('Uygun cikti adi bulunamadi.')


def convert(path, mode='both'):
    path = Path(path).expanduser().resolve()
    if path.suffix.lower() != '.hwt':
        raise ValueError('Yalnizca .hwt dosyalari desteklenir.')
    outer = read_archive(path)
    if INNER not in outer:
        raise ValueError('Bu HWT yapisi desteklenmiyor: com.huawei.watchface bulunamadi.')
    try:
        inner = read_archive(io.BytesIO(outer[INNER]))
    except zipfile.BadZipFile as e:
        raise ValueError('Ic paket ZIP degil; kaynak XML/gorseller olmadan proje olusturulamiyor.') from e
    report = inspect(outer, inner)
    report.update({'source': str(path), 'source_sha256': digest(path.read_bytes()), 'outputs': [], 'studio_import_tested': False})
    report['warnings'] = []
    if not report['has_model_json']:
        report['warnings'].append('model.json bulunamadi; Theme Studio 11.0.20.310 icin import garantisi yok.')
    report['warnings'].append('Paketler yalnizca yapisal olarak dogrulandi. Theme Studio GUI testi gereklidir.')
    has_bin = any(is_compiled(k) for k in list(outer) + list(inner))
    modes = ['full', 'source'] if mode == 'both' and has_bin else ['source' if mode == 'source' else 'full'] if mode == 'both' else [mode]
    for current in modes:
        new_inner = {k:v for k,v in inner.items() if current != 'source' or not is_compiled(k)}
        new_outer = {k:v for k,v in outer.items() if current != 'source' or not is_compiled(k)}
        new_outer[INNER] = pack(new_inner)
        data = pack(new_outer)
        # Verify contents round-trip. No XML, image, or retained file is rewritten.
        check_outer = read_archive(io.BytesIO(data))
        check_inner = read_archive(io.BytesIO(check_outer[INNER]))
        if files_only(check_outer) != files_only(new_outer) or files_only(check_inner) != files_only(new_inner):
            raise ValueError('Paket icerigi dogrulanamadi.')
        inspect(check_outer, check_inner)
        suffix = 'ThemeStudio' if current == 'full' else 'ThemeStudio_Source'
        dest = next_path(path.with_name(f'{path.stem}_{suffix}.hwt'))
        with dest.open('xb') as f:
            f.write(data)
        report['outputs'].append({'mode': current, 'path': str(dest), 'size_bytes': len(data), 'sha256': digest(data),
            'removed_entries': [prefix+k for prefix, old, new in [('outer:',outer,new_outer),('inner:',inner,new_inner)] for k in old if k not in new],
            'retained_files_byte_identical': True})
        print('OLUSTURULDU:', dest)
    report_path = next_path(path.with_name(path.stem + '_ThemeStudio_Report.json'))
    with report_path.open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print('RAPOR:', report_path)
    for warning in report['warnings']:
        print('UYARI:', warning)
    return report


def main():
    parser = argparse.ArgumentParser(description='HWT Theme Studio kaynak paketleyici (deneysel import).')
    parser.add_argument('files', nargs='*', help='HWT dosyalari; birden fazla olabilir.')
    parser.add_argument('--mode', choices=['both','full','source'], default='both', help='Varsayilan: both; full BIN korur, source watchface.bin dosyasini cikarir.')
    args = parser.parse_args()
    paths = args.files
    if not paths:
        # Also supports double-clicking the Python file and selecting files.
        try:
            from tkinter import Tk, filedialog
            root = Tk(); root.withdraw()
            paths = filedialog.askopenfilenames(title='HWT dosyalarini sec', filetypes=[('HWT','*.hwt')]); root.destroy()
        except Exception:
            parser.print_help()
        if not paths:
            return 0
    errors = 0
    for path in paths:
        try:
            print('\nISLENIYOR:', path)
            convert(path, args.mode)
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, ET.ParseError, NotImplementedError) as e:
            errors += 1
            print('HATA:', path, '-', e, file=sys.stderr)
    print(f'\nTamamlandi: {len(paths)-errors} basarili paketleme, {errors} hata.')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
