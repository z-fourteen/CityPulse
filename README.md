# CityPulse

## AMap JS API setup

CityPulse uses PyQt6 WebEngine for the interactive AMap JS API map surface.

Use the `db_env` Conda environment:

```powershell
conda activate db_env
conda install -c conda-forge pyqtwebengine
```

Configure AMap in `backend/.env`:

```env
AMAP_WEB_KEY=your_amap_web_js_key
AMAP_WEB_SERVICE_KEY=your_amap_web_service_key
AMAP_SECURITY_JS_CODE=your_local_development_security_code
AMAP_SERVICE_HOST=
AMAP_MAP_STYLE=amap://styles/normal
```

For production-like use, prefer setting `AMAP_SERVICE_HOST` to a backend or
reverse-proxy endpoint that appends the security key server-side. For local
course demos, `AMAP_SECURITY_JS_CODE` can be used by the embedded WebEngine
page before loading the AMap script.

If `AMAP_WEB_KEY` is empty, the client should keep using the local fallback map
canvas until the Web map component is enabled.
