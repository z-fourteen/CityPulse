# Search Benchmark

- generated_at: `20260705_155205`

## Keywords

- `city_id`: `92`
- `city_keyword`: `阜新市`
- `theme_id`: `5`
- `theme_keyword`: `自然生态`
- `route_keyword`: `北京中轴文化漫步`
- `poi_keyword`: `陈街花园用户发现`

## Single Query

| Query | Keyword | Avg ms | P50 ms | P95 ms | P99 ms | Rows |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| homepage_updated_cache |  | 29.219 | 28.918 | 33.801 | 35.473 | 20 |
| search_city_keyword | 阜新市 | 25.457 | 25.236 | 30.121 | 31.733 | 14 |
| search_theme_keyword | 自然生态 | 31.712 | 31.851 | 36.995 | 40.848 | 20 |
| search_route_keyword | 北京中轴文化漫步 | 23.593 | 24.621 | 28.865 | 29.806 | 1 |
| search_poi_keyword | 陈街花园用户发现 | 9.368 | 9.625 | 12.495 | 13.445 | 8 |

## Notes

- `homepage_updated_cache` is the normal homepage path without keyword search.
- Search queries use `Route_Stats_Cache`, not the dynamic `Route_Stats` view.
- `LIKE '%keyword%'` is intentionally kept for course-scope simplicity; FULLTEXT/ngram is a future extension.
