# Huawei HWT Watchface Tools

Python utilities to extract, repack and experimentally prepare source-containing Huawei `.hwt` watchface archives for Theme Studio using Windows drag-and-drop.

## Windows standalone app (EXE)

The Windows GUI offers **Extract HWT** and **Repack folder** in one executable. Python/Pillow are bundled into the compiled EXE.

**Download/build:** Open [GitHub Actions](https://github.com/emrahb-ai/Huawei-hwt-Watchface-Extractor-Repack-Tools/actions/workflows/windows-exe.yml), choose **Run workflow**, wait until the run finishes successfully, then download the artifact **Huawei-HWT-Tools-Windows-x64** and unzip it to get `Huawei-HWT-Tools.exe`. Automatic builds also run when GUI/extractor/repacker code changes.

**Usage:** Select an HWT file to Extract; edit PNG files in the resulting same-named folder (resizing is supported in image records; layout positions are not automatically updated); then select that folder for Repack. The original HWT must remain beside the folder. Dragging an HWT file or working folder onto the EXE icon is supported too.

**Validation status:** The extractor has been tried on Windows by the project owner. The repacker and the compiled Windows EXE still require end-to-end tests on Windows and an actual Huawei watch. Do not overwrite your original watchface.

## Features
- Drag an `.hwt` file onto `extract_huawei_watchface.py`: extracts archive contents to a same-named folder and converts compatible `com.huawei.watchface` BGRA/RLE images to PNGs.
- Edit extracted PNG images including their pixel dimensions (layout may need manual adjustment).
- Drag the extracted folder onto `repack.py`: builds `com.huawei.watchface_repack` and `<original>_repack.hwt`.
- Preserves unknown image records and unmodified image data.
- Supports edits to extracted preview files and `description.xml`.

## Experimental Theme Studio source converter (v1.0)

[Python converter](HWT_ThemeStudio_Converter.py) · [Windows drag-and-drop launcher](HWT_Drag_Drop.bat)

Repackages source-containing Huawei HWT archives for experimental import into Huawei Theme Studio. This is separate from the existing binary image extractor/repacker and is not included in the standalone EXE.

### Supported input

- Outer ZIP containing `description.xml`, `preview/cover.jpg` and a nested ZIP named `com.huawei.watchface`.
- Inner ZIP containing `watchface/watch_face_config.xml`, `watchface/watch_face_info.xml` and `watchface/res/` assets.
- Already compiled-only, encrypted or unsupported packages are not reconstructed into editable projects.

### Windows usage

1. Download the repository (Code → Download ZIP) and extract it. Keep both converter files together.
2. Install Python 3.9+ if needed. The converter uses only the standard library; Pillow is not needed for this tool.
3. Drag one or more `.hwt` files onto `HWT_Drag_Drop.bat`.
4. Try importing the generated HWT variants using Theme Studio's Import command.

Command-line alternative:

```powershell
py HWT_ThemeStudio_Converter.py "C:\path\My Watchface.hwt"
py HWT_ThemeStudio_Converter.py --mode source "C:\path\My Watchface.hwt"
```

| Output | Purpose |
| --- | --- |
| `<name>_ThemeStudio.hwt` | Repacked archive retaining the compiled BIN and source resources. |
| `<name>_ThemeStudio_Source.hwt` | Source-only variant removing the known `watchface.bin` payload. |
| `<name>_ThemeStudio_Report.json` | Archive validation, SHA-256 hashes, resource counts, missing-project-metadata warnings and output details. |

Default `--mode both` produces both variants when a known BIN is present, otherwise only the full variant. `--mode full` and `--mode source` select a single variant. Outputs are created beside the input, with numbered names if necessary; originals are never overwritten. The report contains local file paths; redact them before sharing.

### Validation and limitations

- Both ZIP levels are read with CRC validation, and retained inner resources and outer files (apart from the repacked nested archive itself) are compared byte-for-byte after packaging.
- XML, PNG assets, previews, layout coordinates and existing AOD resources are retained without editing. Image-reference checks are heuristic, not full Theme Studio schema validation.
- Structural conversion was tested on a 466 × 466 source-containing HWT with 219 PNG resources and 105 XML layers. Both output variants passed package checks.
- **Actual import into Theme Studio 11.0.20.310 is not yet verified.** Missing `.design`, `model.json` or `.projectInfo` metadata is not generated. Repackaging does not guarantee an editable project, device installation or signature validity.
- Use only watchfaces you own or have permission to modify. No proprietary sample watchfaces are distributed.

### Türkçe — Theme Studio dönüştürücü (deneysel)

1. Depoyu ZIP olarak indirin ve çıkarın. Python betiği ile BAT dosyası aynı klasörde bulunmalıdır.
2. Python 3.9 veya üzerini yükleyin. Bu araç için ek kütüphane gerekmez.
3. Bir veya birden fazla `.hwt` dosyasını `HWT_Drag_Drop.bat` üzerine sürükleyip bırakın.
4. Orijinal dosyanın yanında oluşan `_ThemeStudio.hwt` (BIN korunur) ve varsa `_ThemeStudio_Source.hwt` (BIN çıkarılır) dosyalarını Theme Studio üzerinden import etmeyi deneyin.

JSON raporunda kaynak sayısı, SHA-256 değerleri, doğrulama sonuçları ve eksik proje bilgileri yer alır. Orijinal HWT değiştirilmez. Yalnızca kaynak XML ve görselleri bulunan desteklenen ZIP yapıları işlenir. **Theme Studio 11.0.20.310 gerçek import testi henüz yapılmamıştır.** Eksik proje metadatası oluşturulmaz; import veya saat üzerinde kurulum garantisi verilmez.

## Requirements
Python 3.9+ and Pillow:

```powershell
py -m pip install -r requirements.txt
```

## How to use
1. Keep an original backup of your `.hwt`.
2. Drag the `.hwt` file onto `extract_huawei_watchface.py`.
3. Open the new folder (same name as the archive, without `.hwt`) and edit the `watchface_extracted/image_NNN.png` images.
4. Keep image dimensions unchanged, and retain the original `.hwt` alongside the extracted folder.
5. Drag the extracted folder onto `repack.py`.
6. Find `<name>_repack.hwt` beside the original archive.

The extractor avoids overwriting existing folders; the repacker avoids overwriting existing outputs.

## Türkçe
1. `.hwt` dosyasını `extract_huawei_watchface.py` üzerine sürükleyip bırakın.
2. Aynı isimli klasördeki `watchface_extracted` alt klasöründen PNG'leri düzenleyin.
3. Görsellerin piksel ölçülerini değiştirmeyin.
4. Çalışma klasörünü `repack.py` üzerine sürükleyip bırakın.
5. Orijinal dosyanın yanında `_repack.hwt` dosyası oluşturulur.

## Limitations
Supported image format: the Huawei BGRA/RLE records observed in the tested watchface. Other records are preserved rather than decoded. Rebuilding an archive does **not** guarantee installation through Huawei Health or compatibility with all watch models. Huawei trademarks belong to their respective owners. This is an independent community tool.

Do not commit proprietary watchfaces, copyrighted assets, or personal files.
## Resizing PNG images / Görsel ölçülerini değiştirme

The repacker supports both changed PNG file size (KB) and changed PNG pixel dimensions (width × height). It re-encodes the edited PNG in the watchface BGRA/RLE format and rebuilds the image-record offsets and lengths. **Important:** `layout.protobuf` is preserved, not recalculated. Images that are larger or smaller might be incorrectly placed or clipped on the watch. Device compatibility is not yet confirmed.

Repacker, PNG görsellerinin hem dosya boyutunun hem de piksel genişlik/yüksekliğinin değişmesini kabul eder. Fakat `layout.protobuf` içindeki yerleşim koordinatları otomatik güncellenmez. Saat ekranında konum/kırpılma sorunu oluşabilir.

## Experimental layout coordinates editor

Huawei watchface positions can be stored in `layout.protobuf`. This project's **experimental** editor recognizes 11 bounding boxes in the tested HWT file. These boxes look like x/y/width/height fields, but their meanings and association with individual PNGs have **not** been fully verified.

```powershell
py hwt_layout_editor.py inspect "path\\to\\extracted_folder"
```

Edit `watchface_extracted/layout_boxes.json` (x/y/width/height only), then:

```powershell
py hwt_layout_editor.py apply "path\\to\\extracted_folder"
```

The original layout is backed up and `repack.py` now embeds the modified `layout.protobuf` in the rebuilt `.hwt`. **Important:** This does not automatically match resized day-of-week image assets to their widgets; test alignment and clipping before using on a watch. Start with small coordinate adjustments and keep the original HWT. The graphical app does not yet provide visual coordinate editing.

