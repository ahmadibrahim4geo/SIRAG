# Operational reference — master plan §12

Normative owner-authored guidance, reproduced from the project's master plan. Implementation evidence is tracked separately; this is not proof of execution.

## 12. اختيار محرك GIS والتحليل البرمجي

### 12.1 اكتشاف البيئة والتوافق

افحص البرامج المثبتة وإصداراتها وبيئات Python وR والمحركات والتراخيص المتاحة وRAM والتخزين وحجم البيانات وCPU/GPU عند الحاجة. لا تخلط بيئة ArcGIS Pro مع ArcMap أو QGIS، ولا تغير بيئة المستخدم أو تثبت مكتبات دون تصريح. استخدم بيئة معزولة وملفات إصدارات قابلة للإعادة. افحص توفر الأداة وخوارزميتها وتوثيقها للإصدار الفعلي، لا مجرد إمكانية import. عند غياب محرك معين ابحث عن بديل مجاني مكافئ علميًا، ووضح الفروق في المعاملات والخوارزميات. لا تعد الخرائط المتشابهة بصريًا دليلًا على التكافؤ العددي.

| المحرك/المكتبة | الأدوار |
|---|---|
| ArcGIS Pro / ArcPy | Geoprocessing، Spatial/Network Analyst حسب الترخيص، Layout، APRX، Toolbox |
| ArcMap / ArcPy | دعم الإرث عند وجوده، مراعاة Python والإصدار والتراخيص، MXD |
| QGIS / PyQGIS / Processing | تحليل Vector/Raster/Network، Layout، QGZ، Modeler |
| GRASS GIS، SAGA GIS، WhiteboxTools | التضاريس والهيدرولوجيا والتحليلات الراسترية، بحسب التوافق الفعلي |
| GDAL/OGR، Rasterio، PROJ/PyProj | القراءة والكتابة وإعادة الإسقاط والمعالجة الراسترية |
| GeoPandas، Shapely، Pyogrio | بيانات متجهة وهندسة مكانية |
| PySAL، ESDA، libpysal، spreg، MGWR، spopt، Pointpats | الإحصاء المكاني والأوزان والانحدار واختيار المواقع |
| GSTools، PyKrige | الاستيفاء الجيوإحصائي والتحقق |
| OSMnx، NetworkX، Pandana | الطرق والشبكات وإمكانية الوصول |
| PostGIS، DuckDB Spatial | قواعد البيانات والتحليل واسع الحجم |
| Google Earth Engine | معالجة فضائية واسعة النطاق بحسب التسجيل والسياسات والحصص |
| Xarray، Dask، Xclim، MetPy، wrf-python | بيانات المناخ والأرصاد متعددة الأبعاد |
| R / sf / terra | التحليل الجغرافي والإحصائي |
| SNAP، TorchGeo، RSGISLib | المرئيات الفضائية والاستشعار عن بعد وGeoAI |
| PDAL | سحب نقطية وLiDAR |
| PySheds، Landlab، RichDEM | الهيدرولوجيا والجيومورفولوجيا والتضاريس؛ تحقق من صيانة المكتبات |
| PyLandStats، ANUGA، Tobler | المشهد الطبيعي، نمذجة الفيضانات، الاستيفاء المساحي والسكاني |
| Scikit-learn، XGBoost، SpatialML (تحقق من المشروع المقصود) | تعلم الآلة؛ تحقق من الفصل المكاني والتقييم |

اختر محركًا واحدًا مسؤولًا عن كل مرحلة، ومخرجات تبادلية مثل GeoPackage/GeoTIFF/Parquet بدل تحويلات متكررة غير ضرورية. سجل `engine_id, version, executable, license_status, capabilities, algorithm_id, parameters, run_status, artifacts`. قارن المحركات على بيانات اصطناعية ذات إجابة معروفة؛ لا تزعم نتائج Native ArcGIS/QGIS إذا نفذت ببديل Python فقط.
