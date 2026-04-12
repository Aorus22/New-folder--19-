# Desktop App - Cara Compile ke EXE

## Prerequisites
- Python 3.11+
- Node.js 18+

## Build & Compile

### 1. Build Frontend (React)
```bash
cd frontend
npm run build
```

### 2. Compile ke EXE (dari folder desktop)

#### Opsi A: Menggunakan PyInstaller (Recommended)
```bash
cd desktop

# Install pyinstaller
uv pip install pyinstaller

# Build exe satu file
pyinstaller --onefile --noconsole --name="desktop-app" main.py

# Atau jika pakai uv
uv pip install pyinstaller && pyinstaller --onefile --noconsole --name="desktop-app" main.py
```

#### Opsi B: Menggunakan Nuitka (Lebih Optimal)
```bash
cd desktop

# Install nuitka
uv pip install nuitka

# Build exe
nuitka --onefile --windows-disable-console --windows-icon-from-ico=icon.ico main.py
```

### 3. Output
- **PyInstaller**: `desktop/dist/desktop-app.exe`
- **Nuitka**: `main.exe`

## Run Development
```bash
# Terminal 1 - Frontend dev mode (optional)
cd frontend
npm run dev

# Terminal 2 - Desktop app
cd desktop
uv run main.py
# atau
python main.py
```

## Catatan Penting
- Pastikan `frontend/dist/index.html` sudah ada sebelum compile desktop app
- `--noconsole` flag menghilangkan console window saat app berjalan
- Untuk custom icon, tambahkan `--icon=path/to/icon.ico`
