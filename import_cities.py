"""
Import China city data from AMap API into CityPulse city table.
"""
import json
import urllib.request
import urllib.parse
import time

import pymysql
from pymysql.cursors import DictCursor

AMAP_KEY = '875e7d8a2f69c61e5e75777662a3c844'


def amap_api(params):
    base = 'https://restapi.amap.com/v3/config/district'
    params['key'] = AMAP_KEY
    url = base + '?' + urllib.parse.urlencode(params)
    time.sleep(0.3)
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode('utf-8'))


def get_region(province_code):
    """Determine geographic region from province code."""
    pc = int(province_code)
    if pc in (11, 12, 13, 14, 15):
        return '华北'
    if pc in (21, 22, 23):
        return '东北'
    if pc in (31, 32, 33, 34, 35, 36, 37):
        return '华东'
    if pc in (41, 42, 43):
        return '华中'
    if pc in (44, 45, 46):
        return '华南'
    if pc in (50, 51, 52, 53, 54):
        return '西南'
    if pc in (61, 62, 63, 64, 65):
        return '西北'
    if pc in (71, 81, 82):
        return '港澳台'
    return ''


PINYIN_TABLE = {
    '北': 'B', '北': 'B',  # 北京
    '上': 'S',  # 上海
    '天': 'T',  # 天津
    '石': 'S', '唐': 'T', '秦': 'Q', '邯': 'H', '邢': 'X', '保': 'B', '张': 'Z', '承': 'C',
    '沧': 'C', '廊': 'L', '衡': 'H',  # 河北
    '太': 'T', '大': 'D', '阳': 'Y', '长': 'C', '晋': 'J', '朔': 'S', '忻': 'X', '吕': 'L',
    '临': 'L', '运': 'Y',  # 山西 - not all, we'll use a generic approach
}


def get_first_pinyin(char):
    """Get pinyin first letter for a Chinese character using built-in approach."""
    if char in PINYIN_TABLE:
        return PINYIN_TABLE[char]
    try:
        # Unicode CJK Unified Ideographs range
        cp = ord(char)
        if 0x4E00 <= cp <= 0x9FFF:
            # We'll use a simple lookup or return empty - pypinyin not available
            pass
    except:
        pass
    return ''


def run():
    # 1. Read cities.json
    with open('cities.json', 'r', encoding='utf-8') as f:
        cities_json = json.load(f)

    print(f"Loaded {len(cities_json)} cities from cities.json")

    city_by_code = {}
    for c in cities_json:
        city_by_code[c['code']] = {'name': c['name'], 'provinceCode': c['provinceCode']}

    # 2. Get all provinces from AMap
    print("Fetching provinces from AMap...")
    data = amap_api({'subdistrict': '1', 'extensions': 'base'})
    provinces_from_amap = {}
    if data.get('districts') and data['districts'][0].get('districts'):
        for p in data['districts'][0]['districts']:
            adcode = p.get('adcode', '')
            pcode = adcode[:2] if len(adcode) >= 2 else ''
            pname = p.get('name', '')
            provinces_from_amap[pcode] = {'name': pname, 'adcode': adcode}

    print(f"Got {len(provinces_from_amap)} provinces")

    # 3. For each province, get cities
    print("Fetching cities from AMap per province...")
    city_records = []
    for pcode in sorted(provinces_from_amap.keys()):
        pname = provinces_from_amap[pcode]['name']

        data2 = amap_api({'keywords': pname, 'subdistrict': '1', 'extensions': 'base'})
        if data2.get('districts') and data2['districts'][0].get('districts'):
            for city in data2['districts'][0]['districts']:
                adcode = city.get('adcode', '')
                cname = city.get('name', '')
                center = city.get('center', '')
                level = city.get('level', '')

                if level not in ('city', 'district'):
                    continue

                # For municipalities (北京/上海/天津/重庆), the city level is "district"
                # We need to handle this specially
                if level == 'district' and pcode in ('11', '12', '31', '50'):
                    # For municipalities, use province data as city data
                    city_code = pcode + '01'
                    if city_code not in city_by_code:
                        continue
                elif level == 'city':
                    city_code = adcode[:4]
                else:
                    continue

                lat = lng = None
                if center:
                    parts = center.split(',')
                    if len(parts) == 2:
                        lng = float(parts[0])
                        lat = float(parts[1])

                city_records.append({
                    'code': city_code,
                    'name': cname,
                    'provinceCode': pcode,
                    'province': pname,
                    'latitude': lat,
                    'longitude': lng,
                    'adcode': adcode
                })

        if len(city_records) % 30 == 0:
            print(f"  ... collected {len(city_records)} cities so far")

    print(f"Total cities collected from AMap: {len(city_records)}")

    # 4. Match with cities.json and prepare data
    matched = 0
    for rec in city_records:
        code = rec['code']
        if code in city_by_code:
            matched += 1

    print(f"Matched {matched}/{len(city_records)} cities with cities.json")

    # 5. Connect to DB and insert
    print("Connecting to CityPulse database...")
    conn = pymysql.connect(
        host='127.0.0.1', port=3306,
        user='root', password='zhaoguohua',
        database='CityPulse', charset='utf8mb4',
        cursorclass=DictCursor
    )

    try:
        cursor = conn.cursor()

        # Get existing city names
        cursor.execute('SELECT city_name, province FROM city')
        existing = {(r['city_name'], r['province']) for r in cursor.fetchall()}
        print(f"Existing city records in DB: {len(existing)}")

        # Also get existing pinyin_initials to maintain consistency
        cursor.execute('SELECT city_name, pinyin_initial FROM city WHERE pinyin_initial IS NOT NULL AND pinyin_initial != ""')
        existing_py = {r['city_name']: r['pinyin_initial'] for r in cursor.fetchall()}

        # Prepare insert data
        to_insert = []
        for rec in city_records:
            key = (rec['name'], rec['province'])
            if key in existing:
                continue
            if rec['code'] not in city_by_code:
                continue

            region = get_region(rec['provinceCode'])
            cname = rec['name']

            # Get pinyin from existing records if possible
            py = existing_py.get(cname, '')

            to_insert.append({
                'city_name': cname,
                'province': rec['province'],
                'region': region,
                'pinyin_initial': py if py else None,
                'latitude': rec['latitude'],
                'longitude': rec['longitude'],
                'description': f'{rec["province"]}下辖城市{cname}' if region else ''
            })

        print(f"New cities to insert: {len(to_insert)}")

        if to_insert:
            sql = """INSERT INTO city
                     (city_name, province, region, pinyin_initial, latitude, longitude, description)
                     VALUES (%(city_name)s, %(province)s, %(region)s, %(pinyin_initial)s,
                             %(latitude)s, %(longitude)s, %(description)s)"""

            batch_size = 50
            for i in range(0, len(to_insert), batch_size):
                batch = to_insert[i:i + batch_size]
                cursor.executemany(sql, batch)
                conn.commit()
                print(f"  Inserted batch {i // batch_size + 1}: {len(batch)} cities")

        # Verify
        cursor.execute('SELECT COUNT(*) as cnt FROM city')
        total = cursor.fetchall()[0]['cnt']
        print(f"\nTotal cities in DB after import: {total}")

        cursor.execute(
            'SELECT city_name, province, latitude, longitude FROM city ORDER BY city_id DESC LIMIT 5')
        print("Latest 5 records:")
        for r in cursor.fetchall():
            print(f"  {r['city_name']} - {r['province']} ({r['latitude']}, {r['longitude']})")

    finally:
        conn.close()

    print("Done!")


if __name__ == '__main__':
    run()