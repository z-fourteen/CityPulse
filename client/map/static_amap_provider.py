from urllib.parse import quote, urlencode

from citywalk_backend.core.config import amap_config


class StaticAMapProvider:
    endpoint = "https://restapi.amap.com/v3/staticmap"

    def is_configured(self):
        return bool((amap_config.web_service_key or amap_config.web_key).strip())

    def route_url(self, pois, size=(520, 360), zoom=None):
        points = self._valid_points(pois)
        if not self.is_configured() or not points:
            return None

        params = self._base_params(size=size, zoom=zoom)
        params["markers"] = self._markers(points)
        if len(points) >= 2:
            params["paths"] = self._path(points)
        return f"{self.endpoint}?{urlencode(params)}"

    def footprint_url(self, route_items, size=(760, 360), zoom=None):
        points = []
        paths = []
        for item in route_items or []:
            route_points = self._valid_points(item.get("pois") or [])
            if route_points:
                points.extend(route_points[:1])
            if len(route_points) >= 2:
                paths.append(self._path(route_points, color="0x944717", weight=4))

        if not self.is_configured() or not points:
            return None

        params = self._base_params(size=size, zoom=zoom)
        params["markers"] = self._markers(points[:12])
        if paths:
            params["paths"] = "|".join(paths[:6])
        return f"{self.endpoint}?{urlencode(params)}"

    def _base_params(self, size, zoom=None):
        params = {
            "key": amap_config.web_service_key or amap_config.web_key,
            "size": f"{int(size[0])}*{int(size[1])}",
            "scale": 2,
        }
        if zoom:
            params["zoom"] = int(zoom)
        return params

    def _valid_points(self, pois):
        points = []
        for poi in pois or []:
            try:
                lng = float(poi.get("longitude"))
                lat = float(poi.get("latitude"))
            except (TypeError, ValueError):
                continue
            points.append((lng, lat, poi))
        return points

    def _markers(self, points):
        marker_items = []
        for index, (lng, lat, poi) in enumerate(points, start=1):
            label = str(index)
            marker_items.append(
                "mid,0x944717,{label}:{lng},{lat}".format(
                    label=quote(label), lng=lng, lat=lat
                )
            )
        return "|".join(marker_items)

    def _path(self, points, color="0x944717", weight=5):
        coords = ";".join(f"{lng},{lat}" for lng, lat, _poi in points)
        return f"{weight},{color},0.82,,:{coords}"
