"""Turkish texts of the app, keyed by the English text (see i18n.py)."""

TR: dict[str, str] = {
<<<<<<< HEAD
=======
    "CME434 Geographic Information Systems · Karabük University":
        "CME434 Coğrafi Bilgi Sistemleri · Karabük Üniversitesi",
>>>>>>> feature/language-switch
    "Background map (optional)":
        "Altlık harita (isteğe bağlı)",
    "Parcel details. The starting values describe the standard example parcel (500 m², residential, KAKS 0.30); replace them with the details of the parcel you want to value. Hover over the ? icons for explanations.":
        "Parsel bilgileri. Başlangıç değerleri standart örnek parseli anlatır (500 m², konut, KAKS 0,30); bunları değerlemek istediğiniz parselin bilgileriyle değiştirin. Açıklamalar için ? simgelerinin üzerine gelin.",
    "Zoning":
        "İmar durumu",
    "Area (m²)":
        "Alan (m²)",
    "Title deed":
        "Tapu durumu",
    "Listed by":
        "Kimden",
    "The listing gives a KAKS (emsal)":
        "İlanda KAKS (emsal) belirtilmiş",
    "KAKS (emsal)":
        "KAKS (emsal)",
    "Gabari (m)":
        "Gabari (m)",
    "Map & valuation":
        "Harita ve değerleme",
    "Shows the estimated land value across Gölbaşı and gives a value for any location you click.":
        "Gölbaşı genelinde tahmini arsa değerini gösterir ve tıkladığınız her nokta için bir değer verir.",
    "Fair-price check for buyers":
        "Alıcılar için adil fiyat kontrolü",
    "Tells you whether an asking price is reasonable by comparing it with the model's estimate for the same parcel.":
        "Bir ilanın istenen fiyatını aynı parsel için modelin tahminiyle karşılaştırarak fiyatın makul olup olmadığını söyler.",
    "Parcel":
        "Parsel",
    "Result":
        "Sonuç",
    "Fair band: {low} – {high} TL ({band} around the estimate)":
<<<<<<< HEAD
        "Adil bant: {low} – {high} TL (tahminin {band} aralığı)",
=======
        "Adil bant: {low} – {high} TL (tahminin {band} çevresi)",
>>>>>>> feature/language-switch
    "Comparable listings nearby":
        "Yakındaki benzer ilanlar",
    "The five closest listings, to compare prices.":
        "Fiyatları karşılaştırmak için en yakın beş ilan.",
    "Search listings by budget, area and zoning":
        "Bütçe, alan ve imar durumuna göre ilan arama",
    "Finds listings that match your budget and needs, best value first.":
        "Bütçenize ve ihtiyaçlarınıza uyan ilanları bulur, en avantajlısı önce gelir.",
    "Maximum budget (TL)":
        "En yüksek bütçe (TL)",
    "Value class":
        "Değer sınıfı",
    "Show the best N options":
        "En iyi N seçeneği göster",
    "**{n}** listings match. Best value first: listings whose asking price is lowest compared with the model's estimate come first.":
        "**{n}** ilan uyuyor. En avantajlısı önce: istenen fiyatı modelin tahminine göre en düşük olan ilanlar başta gelir.",
    "Scenarios: what if?":
        "Senaryolar: ya şöyle olursa?",
<<<<<<< HEAD
=======
    "Shows how land values would change if something new were built nearby, or if the building rights (KAKS / emsal) or the zoning of a parcel changed. The model re-calculates the value with the change.":
        "Yakına yeni bir şey yapılırsa ya da bir parselin yapılaşma hakkı (KAKS / emsal) veya imar durumu değişirse arsa değerlerinin nasıl değişeceğini gösterir. Model değeri bu değişiklikle yeniden hesaplar.",
>>>>>>> feature/language-switch
    "Land price index map (study-area median = 100)":
        "Arsa fiyat endeksi haritası (çalışma alanı medyanı = 100)",
    "Compares every 30 m cell with a typical location in Gölbaşı. 100 = the district median ({med} TL/m² for the standard parcel), 150 = 50 % more expensive, 70 = 30 % cheaper.":
        "Her 30 m'lik hücreyi Gölbaşı'ndaki tipik bir konumla karşılaştırır. 100 = ilçe medyanı (standart parsel için {med} TL/m²), 150 = %50 daha pahalı, 70 = %30 daha ucuz.",
    "Show by":
<<<<<<< HEAD
        "Gösterim şekli",
=======
        "Gösterim birimi",
>>>>>>> feature/language-switch
    "Price index":
        "Fiyat endeksi",
    "How much of Gölbaşı falls in each price class":
        "Gölbaşı'nın ne kadarı hangi fiyat sınıfında",
    "Share of the 30 m cells, in %.":
<<<<<<< HEAD
        "30 m'lik hücrelerin yüzde kaçının hangi sınıfta olduğu.",
=======
        "30 m'lik hücrelerin yüzdesi.",
>>>>>>> feature/language-switch
    "{high} of the district is more than 60 % above the typical location (index over 160) and {low} is more than 30 % below it (index under 70).":
        "İlçenin {high} kadarı tipik konumdan %60'tan fazla yukarıda (endeks 160'ın üstü), {low} kadarı ise %30'dan fazla aşağıda (endeks 70'in altı).",
    "Upload data & update the model":
        "Veri yükleme ve modeli güncelleme",
    "Lets you add new listings or new facilities and retrain the model with them, then compare the old and the new model.":
        "Yeni ilanlar veya yeni tesisler eklemenizi ve modeli bunlarla yeniden eğitmenizi, sonra eski ve yeni modeli karşılaştırmanızı sağlar.",
    "Model development and evaluation":
        "Modelin geliştirilmesi ve değerlendirilmesi",
    "Shows how the model was chosen and how accurate it is, for readers who want the technical details.":
        "Teknik ayrıntıları merak edenler için modelin nasıl seçildiğini ve ne kadar doğru olduğunu gösterir.",
    "**Active model:** {model} · parameters: `{params}`":
        "**Etkin model:** {model} · parametreler: `{params}`",
    "Download the valuation results":
        "Değerleme sonuçlarını indirme",
    "Lets you download the results for use in Excel, QGIS or ArcGIS.":
        "Sonuçları Excel, QGIS veya ArcGIS'te kullanmak üzere indirmenizi sağlar.",
    "Downloads contain only coordinates, parcel attributes, prices and predictions. Listing numbers, URLs and seller information are never stored in the application.":
        "İndirilen dosyalarda yalnızca koordinatlar, parsel özellikleri, fiyatlar ve tahminler vardır. İlan numaraları, bağlantılar ve satıcı bilgileri uygulamada hiçbir zaman saklanmaz.",
    "About this system":
        "Bu sistem hakkında",
    "Explains the data, the method and the terms used in this application.":
        "Bu uygulamada kullanılan verileri, yöntemi ve terimleri açıklar.",
    "**{title}** estimates the unit value of land (TL/m²) in **{area}** and turns it into maps and decision-support tools for land buyers, appraisers, municipalities and planners.":
        "**{title}**, **{area}** bölgesinde arazinin birim değerini (TL/m²) tahmin eder ve bunu arsa alıcıları, değerleme uzmanları, belediyeler ve planlamacılar için haritalara ve karar destek araçlarına dönüştürür.",
    "Glossary":
        "Sözlük",
    "Study area: {area}":
        "Çalışma alanı: {area}",
<<<<<<< HEAD
=======
    "Web GIS decision support":
        "Web CBS karar desteği",
>>>>>>> feature/language-switch
    "Unit: TL/m²":
        "Birim: TL/m²",
    "DEMO MODE: the app is running on SYNTHETIC test data generated by `src/make_synthetic_sample.py`. These are not real listings or real land values.":
        "DEMO MODU: uygulama `src/make_synthetic_sample.py` ile üretilmiş SENTETİK test verisiyle çalışıyor. Bunlar gerçek ilanlar veya gerçek arsa değerleri değildir.",
    "The background map is only decoration. Choose 'None' to run without any online service.":
        "Altlık harita yalnızca görünüm içindir. Hiçbir çevrimiçi servis kullanmadan çalıştırmak için 'Yok' seçeneğini seçin.",
    "The size of the parcel (or of the share for sale) in square metres.":
        "Parselin (veya satılık hissenin) metrekare cinsinden büyüklüğü.",
    "Who published the listing: the owner, a real-estate office, a construction company or a bank.":
        "İlanı kimin verdiği: sahibi, bir emlak ofisi, bir inşaat firması veya bir banka.",
    "Untick this when the listing gives no KAKS / emsal, which is common for farmland. The model then treats KAKS as 'not stated'.":
        "İlanda KAKS / emsal yoksa bu kutunun işaretini kaldırın; tarlalarda bu sık görülür. Model o zaman KAKS'ı 'belirtilmemiş' olarak kabul eder.",
    "Choose a colour layer: the value in TL/m², or the price index (100 = a typical location).":
        "Bir renk katmanı seçin: TL/m² cinsinden değer veya fiyat endeksi (100 = tipik bir konum).",
    "Click anywhere on the map. The estimate appears on the right.":
        "Haritada herhangi bir yere tıklayın. Tahmin sağ tarafta görünür.",
    "On the right, replace the example parcel details with your own parcel; the estimate updates.":
        "Sağ tarafta örnek parsel bilgilerini kendi parselinizinkilerle değiştirin; tahmin güncellenir.",
    "To check whether a listing's asking price is fair, use the Fair-price check page.":
        "Bir ilanın istenen fiyatının adil olup olmadığını görmek için Adil fiyat kontrolü sayfasını kullanın.",
    "Colour layer":
        "Renk katmanı",
    "Selected location: {lat} N, {lon} E":
        "Seçilen konum: {lat} K, {lon} D",
    "Estimate":
        "Tahmin",
    "Choose a listing from the dataset, or choose 'Enter a new parcel'.":
        "Veri setinden bir ilan seçin ya da 'Yeni bir parsel gir' seçeneğini seçin.",
    "For a new parcel: click its location on the map, then replace the example details and the example asking price with the real ones.":
        "Yeni bir parsel için: haritada konumuna tıklayın, sonra örnek bilgileri ve örnek istenen fiyatı gerçek değerlerle değiştirin.",
    "Read the verdict under the numbers: Underpriced, Fair or Overpriced.":
        "Rakamların altındaki kararı okuyun: Ucuz, Adil veya Pahalı.",
    "Fair band (± % around the predicted value)":
<<<<<<< HEAD
        "Adil bant (tahmini değerin ± %'si)",
=======
        "Adil bant (tahmini değerin ± % çevresi)",
>>>>>>> feature/language-switch
    "Listing {n} · {zoning} · {area} m² · asking {price} TL":
        "İlan {n} · {zoning} · {area} m² · istenen {price} TL",
    "Listing":
        "İlan",
    "For listings in the dataset the prediction is spatial out-of-fold: the model that values this listing was trained without the listings in its 2 km block.":
<<<<<<< HEAD
        "Veri setindeki ilanların tahmini, o ilanı hiç görmemiş bir modelden gelir: model, ilanın bulunduğu 2 km'lik bloktaki ilanlar olmadan eğitildi.",
=======
        "Veri setindeki ilanlar için tahmin mekânsal katlama dışıdır (out-of-fold): bu ilanı değerleyen model, ilanın bulunduğu 2 km'lik bloktaki ilanlar olmadan eğitildi.",
>>>>>>> feature/language-switch
    "Click the parcel location on the map, or type the coordinates.":
        "Parselin konumuna haritada tıklayın ya da koordinatları yazın.",
    "Latitude":
        "Enlem",
    "Longitude":
        "Boylam",
    "Asking price of the whole parcel (TL), example value: replace it":
        "Parselin tamamı için istenen fiyat (TL), örnek değer: değiştirin",
    "The asking price ({asking}) is <b>{pct} above</b> the model's estimate for this parcel ({estimate}). It is within ±{band} of the estimate, so it is <b>fair</b>.":
        "İstenen fiyat ({asking}) bu parsel için modelin tahmininin ({estimate}) <b>{pct} üzerinde</b>. Tahminin ±{band} aralığında olduğu için <b>adil</b>.",
    "Set your maximum budget, the parcel size and the zoning types you want.":
        "En yüksek bütçenizi, parsel büyüklüğünü ve istediğiniz imar türlerini belirleyin.",
    "Choose which value classes to show (Underpriced and Fair are selected by default).":
        "Hangi değer sınıflarının gösterileceğini seçin (Ucuz ve Adil başta seçilidir).",
    "The numbered points on the map match the rows of the table: 1 is the best value for money.":
        "Haritadaki numaralı noktalar tablonun satırlarıyla eşleşir: 1 fiyatına göre en avantajlı ilandır.",
    "All listings":
        "Tüm ilanlar",
    "Best options":
        "En iyi seçenekler",
    "Pick one of the three tabs below.":
        "Aşağıdaki üç sekmeden birini seçin.",
<<<<<<< HEAD
=======
    "Make the change (place a new facility, or set a new KAKS or zoning).":
        "Değişikliği yapın (yeni bir tesis yerleştirin veya yeni bir KAKS ya da imar durumu belirleyin).",
    "Compare 'Current' (today) with 'Scenario' (after the change).":
        "'Mevcut' (bugün) ile 'Senaryo' (değişiklikten sonra) değerlerini karşılaştırın.",
    "New facility (metro, park, ...)":
        "Yeni tesis (metro, park, ...)",
    "Change emsal / zoning of a parcel":
        "Bir parselin emsalini / imarını değiştir",
    "Change emsal for the whole area":
        "Tüm alanın emsalini değiştir",
    "Take one parcel and change its **building rights (KAKS / emsal)** or its **zoning**. KAKS is how much floor area may be built: KAKS 0.30 on a 500 m² parcel allows 150 m². **Current** is the value with the parcel details below; **Scenario** is the value with the new KAKS and zoning.":
        "Bir parsel alın ve **yapılaşma hakkını (KAKS / emsal)** veya **imar durumunu** değiştirin. KAKS ne kadar inşaat alanı yapılabileceğidir: 500 m²'lik parselde KAKS 0,30, 150 m² inşaata izin verir. **Mevcut**, aşağıdaki parsel bilgileriyle değerdir; **Senaryo** ise yeni KAKS ve imar durumuyla değerdir.",
    "Parcel location: {lat} N, {lon} E (click a location on the 'Map & valuation' page to change it).":
        "Parsel konumu: {lat} K, {lon} D (değiştirmek için 'Harita ve değerleme' sayfasında bir konuma tıklayın).",
>>>>>>> feature/language-switch
    "The change to test":
        "Denenecek değişiklik",
    "New KAKS (emsal)":
        "Yeni KAKS (emsal)",
    "New zoning":
        "Yeni imar durumu",
<<<<<<< HEAD
    "Value at every KAKS level":
        "Her KAKS düzeyinde değer",
=======
    "With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning, this parcel would be worth <b>{after} TL/m²</b> instead of {base} TL/m² ({chg}), a change of <b>{gain}</b> for the whole parcel.":
        "KAKS <b>{kaks}</b> ve <b>{zoning}</b> imarıyla bu parselin değeri {base} TL/m² yerine <b>{after} TL/m²</b> olur ({chg}); bu, parselin tamamı için <b>{gain}</b> fark demektir.",
    "Value at every KAKS level":
        "Her KAKS düzeyinde değer",
    "Same location and zoning.":
        "Aynı konum ve imar durumu.",
    "Tree models are flat outside the range of the training data; values for KAKS levels that do not occur in the listings are not reliable.":
        "Ağaç modelleri eğitim verisinin aralığı dışında düz kalır; ilanlarda bulunmayan KAKS düzeyleri için değerler güvenilir değildir.",
    "Give the standard parcel the same KAKS everywhere in the district and see how the whole value map would change, for example if the plan allowed more building everywhere.":
        "Standart parsele ilçenin her yerinde aynı KAKS'ı verin ve tüm değer haritasının nasıl değişeceğini görün; örneğin plan her yerde daha fazla yapılaşmaya izin verseydi.",
    "KAKS of the standard parcel everywhere":
        "Her yerde standart parselin KAKS'ı",
    "Predict the whole area with this KAKS":
        "Tüm alanı bu KAKS ile tahmin et",
>>>>>>> feature/language-switch
    "Read the colours with the legend: blue = cheaper than typical, red = more expensive.":
        "Renkleri lejantla okuyun: mavi = tipik konumdan ucuz, kırmızı = daha pahalı.",
    "The bar chart under the map shows how much of the district falls in each class.":
        "Haritanın altındaki çubuk grafik, ilçenin ne kadarının hangi sınıfa düştüğünü gösterir.",
    "Price class":
        "Fiyat sınıfı",
    "Share of the study area (%)":
        "Çalışma alanındaki payı (%)",
    "Tab 1: download the template, fill in new listings and upload the file. Errors are listed by row.":
        "Sekme 1: şablonu indirin, yeni ilanları doldurun ve dosyayı yükleyin. Hatalar satır satır listelenir.",
    "Tab 2 (optional): upload new facilities such as a planned metro station or park.":
        "Sekme 2 (isteğe bağlı): planlanan bir metro istasyonu veya park gibi yeni tesisleri yükleyin.",
    "Tab 3: retrain the model and compare its accuracy and maps before and after. You can switch back to an earlier model version at the bottom.":
        "Sekme 3: modeli yeniden eğitin, doğruluğunu ve haritaları önce ve sonra olarak karşılaştırın. En altta önceki bir model sürümüne geri dönebilirsiniz.",
    "1 · New listings":
        "1 · Yeni ilanlar",
    "2 · New feature data":
        "2 · Yeni özellik verisi",
    "3 · Update the model":
        "3 · Modeli güncelle",
    "Upload new listings (labels) as **CSV** or **GeoJSON** (Point geometries, WGS84). Required columns: `{lat}`, `{lon}` (CSV only), `{price}`, `{area}`, `zoning`. Optional: `kaks`, `gabari`, `title_deed`, `from_whom`, `date_collected` and any feature column. Missing location features are computed from the local feature grid. Do not include seller names, phone numbers, listing numbers or URLs; such columns are removed.":
        "Yeni ilanları (etiketleri) **CSV** veya **GeoJSON** (Nokta geometrisi, WGS84) olarak yükleyin. Zorunlu sütunlar: `{lat}`, `{lon}` (yalnızca CSV), `{price}`, `{area}`, `zoning`. İsteğe bağlı: `kaks`, `gabari`, `title_deed`, `from_whom`, `date_collected` ve herhangi bir özellik sütunu. Eksik konum özellikleri yerel özellik ızgarasından hesaplanır. Satıcı adı, telefon numarası, ilan numarası veya bağlantı eklemeyin; bu tür sütunlar silinir.",
    "Download CSV template":
        "CSV şablonunu indir",
    "Download GeoJSON template":
        "GeoJSON şablonunu indir",
    "Listing file":
        "İlan dosyası",
    "Upload **new facilities** (for example a new metro station, park, school or hospital) as CSV (`lon`, `lat`, `type`) or GeoJSON points with a `type` property. The matching distance feature of every grid cell is recomputed locally, and all maps and predictions use the updated features.":
        "**Yeni tesisleri** (örneğin yeni bir metro istasyonu, park, okul veya hastane) CSV (`lon`, `lat`, `type`) ya da `type` özelliği olan GeoJSON noktaları olarak yükleyin. Her ızgara hücresinin ilgili mesafe özelliği yerel olarak yeniden hesaplanır ve tüm haritalar ile tahminler güncellenmiş özellikleri kullanır.",
    "Download facility template (CSV)":
        "Tesis şablonunu indir (CSV)",
    "Facility file":
        "Tesis dosyası",
    "Current model: **{model}** trained {date} on {n} listings. Listings on the backend: {total} ({new} uploaded); not yet used by this model: **{pending}**.":
        "Mevcut model: **{model}**, {date} tarihinde {n} ilanla eğitildi. Sunucudaki ilanlar: {total} ({new} yüklenen); bu modelin henüz kullanmadığı: **{pending}**.",
    "Retrain the model with all listings":
        "Modeli tüm ilanlarla yeniden eğit",
    "Model versions":
        "Model sürümleri",
    "The table compares four machine learning models; the one with the lowest error was selected.":
        "Tablo dört makine öğrenmesi modelini karşılaştırır; hatası en düşük olan seçildi.",
    "The figures show the errors on a map and which features matter most (SHAP).":
        "Şekiller hataları harita üzerinde ve hangi özelliklerin en önemli olduğunu (SHAP) gösterir.",
    "Comparison of the models":
        "Modellerin karşılaştırması",
    "Spatial block cross-validation, TL/m²; Test = held-out spatial blocks.":
        "Mekânsal blok çapraz doğrulama, TL/m²; Test = ayrılmış mekânsal bloklar.",
    "CV = spatial cross-validation (tested on unseen 2 km blocks); Test = a separate set of held-out blocks. R² closer to 1 is better; RMSE, MAE (TL/m²) and MAPE (%) are errors, so lower is better. '_log' columns measure the error in relative (percentage) terms.":
        "CV = mekânsal çapraz doğrulama (görülmemiş 2 km'lik bloklarda test); Test = ayrı tutulmuş blok seti. R² 1'e ne kadar yakınsa o kadar iyidir; RMSE, MAE (TL/m²) ve MAPE (%) hatadır, düşük olması iyidir. '_log' sütunları hatayı göreli (yüzde) olarak ölçer.",
    "The selected model explains about <b>{log_pct}</b> of the differences in log price (R² {r2_log}) and {pct_tl} in TL/m² when it is tested on areas it has never seen. Its typical error is large for single parcels (mean absolute error {mae} TL/m²), so the app is best used to compare locations and prices, not as an exact appraisal.":
        "Seçilen model, hiç görmediği alanlarda test edildiğinde log fiyattaki farkların yaklaşık <b>{log_pct}</b> kadarını (R² {r2_log}), TL/m² cinsinden ise {pct_tl} kadarını açıklıyor. Tek tek parseller için tipik hatası büyüktür (ortalama mutlak hata {mae} TL/m²); bu nedenle uygulama kesin bir ekspertiz olarak değil, konumları ve fiyatları karşılaştırmak için en iyi şekilde kullanılır.",
    "SHAP dependence plots (top features)":
        "SHAP bağımlılık grafikleri (en önemli özellikler)",
    "CSV files open in Excel; GeoJSON and GeoTIFF files open in GIS software.":
        "CSV dosyaları Excel'de, GeoJSON ve GeoTIFF dosyaları CBS yazılımlarında açılır.",
    "Press 'Prepare GeoTIFF files' first to create the raster maps.":
        "Raster haritaları oluşturmak için önce 'GeoTIFF dosyalarını hazırla' düğmesine basın.",
    "Tables (open in Excel)":
        "Tablolar (Excel'de açılır)",
    "Listings with predictions (CSV)":
        "Tahminli ilanlar (CSV)",
    "Value map and price index, all grid cells (CSV)":
        "Değer haritası ve fiyat endeksi, tüm ızgara hücreleri (CSV)",
    "GIS files (open in QGIS or ArcGIS)":
        "CBS dosyaları (QGIS veya ArcGIS'te açılır)",
    "Listings with predictions (GeoJSON)":
        "Tahminli ilanlar (GeoJSON)",
    "Prepare GeoTIFF files":
        "GeoTIFF dosyalarını hazırla",
    "Group members":
        "Grup üyeleri",
    "Supervisor":
        "Danışman",
    "Model: {model}, trained {date} on {n} listings. All processing runs on this application's own backend; no external data service is called.":
        "Model: {model}, {date} tarihinde {n} ilanla eğitildi. Tüm işlemler bu uygulamanın kendi sunucusunda çalışır; hiçbir dış veri servisi çağrılmaz.",
<<<<<<< HEAD
=======
    "Gölbaşı Land Valuation":
        "Gölbaşı Arsa Değerleme",
    "Prepared by":
        "Hazırlayanlar",
>>>>>>> feature/language-switch
    "Pages":
        "Sayfalar",
    "Map and model":
        "Harita ve model",
    "Model":
        "Model",
    "Trained":
        "Eğitim tarihi",
    "Spatial-CV R²":
        "Mekânsal CV R²",
    "Enter 0 when the listing does not state it.":
        "İlanda belirtilmemişse 0 girin.",
    "Predicted TL/m²":
        "Tahmini TL/m²",
    "Predicted value, standard parcel":
        "Tahmini değer, standart parsel",
    "Listings":
        "İlanlar",
    "(±15 % = Fair). Click a dot to see its details.":
        "(±%15 = Adil). Ayrıntılar için bir noktaya tıklayın.",
    "Click on the map to value a location":
        "Bir konumu değerlemek için haritaya tıklayın",
    "The estimate for the clicked point and your parcel details will appear here.":
        "Tıklanan noktanın tahmini ve parsel bilgileriniz burada görünecek.",
    "This point is outside the study area grid; the prediction uses the nearest cell and is not reliable.":
        "Bu nokta çalışma alanı ızgarasının dışında; tahmin en yakın hücreyi kullanıyor ve güvenilir değil.",
    "A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about <b>{total}</b> in total. With a price index of {index}, this location is {diff} more expensive than a typical location in Gölbaşı (index 100).":
        "Bu noktadaki {area} m²'lik {zoning} parselinin değeri <b>{unit} TL/m²</b>, toplamda yaklaşık <b>{total}</b> olarak tahmin ediliyor. Fiyat endeksi {index} olan bu konum, Gölbaşı'ndaki tipik bir konumdan (endeks 100) {diff} daha pahalı.",
    "Nearest listing ({dist} m away)":
        "En yakın ilan ({dist} m uzakta)",
    "Location features used by the model (from the local feature store)":
<<<<<<< HEAD
        "Modelin bu nokta için kullandığı konum özellikleri",
=======
        "Modelin kullandığı konum özellikleri (yerel özellik deposundan)",
>>>>>>> feature/language-switch
    "How far the asking price may be from the model's estimate and still count as fair. 15 % is the default of this project.":
        "İstenen fiyatın modelin tahmininden ne kadar uzak olup yine de adil sayılabileceği. Bu projede varsayılan değer %15'tir.",
    "Filled in from your click on the map; you can also type it.":
        "Haritadaki tıklamanızdan doldurulur; isterseniz elle de yazabilirsiniz.",
    "The total price the seller asks for the parcel, not the price per m².":
        "Satıcının parselin tamamı için istediği toplam fiyat; m² fiyatı değil.",
    "The location is outside the study area; the result is not reliable.":
        "Konum çalışma alanının dışında; sonuç güvenilir değil.",
    "Asking price":
        "İstenen fiyat",
    "Predicted value":
        "Tahmini değer",
    "Asking / predicted":
<<<<<<< HEAD
        "İstenen / tahmini",
=======
        "İstenen / tahmin",
>>>>>>> feature/language-switch
    "{diff} compared with the estimate":
        "tahmine göre {diff}",
    "The asking price ({asking}) is <b>{pct} below</b> the model's estimate for this parcel ({estimate}). It is within ±{band} of the estimate, so it is <b>fair</b>.":
        "İstenen fiyat ({asking}) bu parsel için modelin tahmininin ({estimate}) <b>{pct} altında</b>. Tahminin ±{band} aralığında olduğu için <b>adil</b>.",
    "The feature grid has no distance columns that the scenario tool can change.":
        "Özellik ızgarasında senaryo aracının değiştirebileceği mesafe sütunu yok.",
<<<<<<< HEAD
    "Facility type":
        "Tesis türü",
=======
    "Imagine a new metro station, park, school, hospital or main road. Pick its type, **click on the map where it would be built**, then press **Run scenario**. The map then shows how the value of nearby land would change: green = value goes up, red = value goes down.":
        "Yeni bir metro istasyonu, park, okul, hastane veya ana yol düşünün. Türünü seçin, **yapılacağı yere haritada tıklayın**, sonra **Senaryoyu çalıştır** düğmesine basın. Harita, yakındaki arazinin değerinin nasıl değişeceğini gösterir: yeşil = değer artar, kırmızı = değer düşer.",
    "Facility type":
        "Tesis türü",
    "Study-area median at KAKS {k}":
        "KAKS {k} ile çalışma alanı medyanı",
    "{chg} vs KAKS {k}":
        "KAKS {k}'ya göre {chg}",
>>>>>>> feature/language-switch
    "Change (%)":
        "Değişim (%)",
    "Change in value":
        "Değerdeki değişim",
    "District median (index 100)":
        "İlçe medyanı (endeks 100)",
    "standard parcel":
        "standart parsel",
    "Much more expensive":
        "Çok daha pahalı",
    "of the area has an index over 160":
        "alanın endeksi 160'ın üstünde",
    "Much cheaper":
        "Çok daha ucuz",
    "of the area has an index under 70":
        "alanın endeksi 70'in altında",
    "{n} uploaded listing(s) are stored on the backend.":
        "Sunucuda {n} yüklenmiş ilan saklanıyor.",
    "Remove all uploaded listings":
        "Yüklenen tüm ilanları kaldır",
    "Restore the original feature grid":
        "Özgün özellik ızgarasını geri yükle",
    "New model version **{new}** ({date}) replaces {old}. Listings: {before} → {after}.":
        "Yeni model sürümü **{new}** ({date}), {old} sürümünün yerini aldı. İlanlar: {before} → {after}.",
    "Model accuracy before and after the update":
        "Güncellemeden önce ve sonra model doğruluğu",
    "Study-area median before":
        "Önceki çalışma alanı medyanı",
    "Study-area median after":
        "Sonraki çalışma alanı medyanı",
    "Active model version":
        "Etkin model sürümü",
    "Spatial CV R² (best model)":
        "Mekânsal CV R² (en iyi model)",
    "tested on unseen 2 km blocks":
        "görülmemiş 2 km'lik bloklarda test edildi",
    "Spatial CV R², log price":
        "Mekânsal CV R², log fiyat",
    "relative (percentage) error":
        "göreli (yüzde) hata",
    "Random K-fold R² (same model)":
        "Rastgele K-katlı R² (aynı model)",
    "ignores space, usually optimistic":
        "mekânı yok sayar, genelde iyimserdir",
    "All hyper-parameter tuning trials":
        "Tüm hiperparametre ayarlama denemeleri",
    "Model comparison table (CSV)":
        "Model karşılaştırma tablosu (CSV)",
    "Data":
        "Veri",
    "Method":
        "Yöntem",
    "Disclaimer":
        "Uyarı",
    "Predicted unit value":
        "Tahmini birim değer",
    "per square metre":
        "metrekare başına",
    "{diff} vs the district median (100)":
        "ilçe medyanına (100) göre {diff}",
    "Whole parcel":
        "Parselin tamamı",
    "{area} m² × unit value":
        "{area} m² × birim değer",
    "A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about <b>{total}</b> in total. With a price index of {index}, this location is {diff} cheaper than a typical location in Gölbaşı (index 100).":
        "Bu noktadaki {area} m²'lik {zoning} parselinin değeri <b>{unit} TL/m²</b>, toplamda yaklaşık <b>{total}</b> olarak tahmin ediliyor. Fiyat endeksi {index} olan bu konum, Gölbaşı'ndaki tipik bir konumdan (endeks 100) {diff} daha ucuz.",
    "A {area} m² {zoning} parcel at this point is estimated at <b>{unit} TL/m²</b>, about <b>{total}</b> in total. With a price index of {index}, this location is about the same as a typical location in Gölbaşı (index 100).":
        "Bu noktadaki {area} m²'lik {zoning} parselinin değeri <b>{unit} TL/m²</b>, toplamda yaklaşık <b>{total}</b> olarak tahmin ediliyor. Fiyat endeksi {index} olan bu konum, Gölbaşı'ndaki tipik bir konumla (endeks 100) hemen hemen aynı.",
    "The asking price ({asking}) is <b>{pct} above</b> the model's estimate for this parcel ({estimate}). It is more than {band} above the estimate, so it is <b>overpriced</b>; a fair price would be at most {limit}.":
        "İstenen fiyat ({asking}) bu parsel için modelin tahmininin ({estimate}) <b>{pct} üzerinde</b>. Fark {band} sınırını aştığı için <b>pahalı</b>; adil bir fiyat en fazla {limit} olurdu.",
    "The asking price ({asking}) is <b>{pct} below</b> the model's estimate for this parcel ({estimate}). It is more than {band} below the estimate, so it is <b>underpriced</b>, a possible bargain (check the listing for a reason, such as a shared title).":
        "İstenen fiyat ({asking}) bu parsel için modelin tahmininin ({estimate}) <b>{pct} altında</b>. Fark {band} sınırından büyük olduğu için <b>ucuz</b>, yani fırsat olabilir (hisseli tapu gibi bir neden olup olmadığına ilanda bakın).",
<<<<<<< HEAD
    "Run scenario":
        "Senaryoyu çalıştır",
    "Allowed types:":
        "İzin verilen türler:",
    "Retraining with spatial block CV ...":
        "Model yeniden eğitiliyor, biraz sürebilir ...",
=======
    "The model recalculates the distance from every nearby cell to the nearest facility of this type and predicts the value again.":
        "Model, yakındaki her hücreden bu türdeki en yakın tesise olan mesafeyi yeniden hesaplar ve değeri yeniden tahmin eder.",
    "Run scenario":
        "Senaryoyu çalıştır",
    "Cells affected":
        "Etkilenen hücre",
    "Mean change, within 1 km":
        "Ortalama değişim, 1 km içinde",
    "Mean change, 1-3 km":
        "Ortalama değişim, 1-3 km",
    "Largest change":
        "En büyük değişim",
    "Distances of the affected cells were recomputed locally as min(old distance, distance to the new facility); the model then re-predicted those cells.":
        "Etkilenen hücrelerin mesafeleri yerel olarak min(eski mesafe, yeni tesise mesafe) şeklinde yeniden hesaplandı; model sonra bu hücreleri yeniden tahmin etti.",
    "Current":
        "Mevcut",
    "with today's parcel details":
        "bugünkü parsel bilgileriyle",
    "Scenario":
        "Senaryo",
    "{chg} after the change":
        "değişiklikten sonra {chg}",
    "Parcel value change":
        "Parsel değerindeki değişim",
    "for the whole parcel":
        "parselin tamamı için",
    "Allowed types:":
        "İzin verilen türler:",
    "Retraining with spatial block CV ...":
        "Mekânsal blok CV ile yeniden eğitiliyor ...",
>>>>>>> feature/language-switch
    "Use {version}":
        "{version} sürümünü kullan",
    "defaults":
        "varsayılanlar",
    "Moran's I of residuals":
        "Artıkların Moran's I değeri",
    "p = {p}; near 0 = little spatial pattern left":
        "p = {p}; 0'a yakın = geriye az mekânsal örüntü kaldı",
    "Download {file}":
        "{file} dosyasını indir",
    "Both layers show the standard parcel:":
        "İki katman da standart parseli gösterir:",
    "Study-area median":
        "Çalışma alanı medyanı",
    "standard parcel, price index 100":
        "standart parsel, fiyat endeksi 100",
<<<<<<< HEAD
=======
    "The new facility is not closer than the existing ones to any cell.":
        "Yeni tesis hiçbir hücreye mevcut tesislerden daha yakın değil.",
    "Building a new <b>{kind}</b> here would change the value of land within 1 km by <b>{chg}</b> on average, according to the model. Land farther away is affected less, because other facilities of this type are already closer.":
        "Modele göre buraya yeni bir <b>{kind}</b> yapılması, 1 km içindeki arazinin değerini ortalama <b>{chg}</b> değiştirir. Daha uzaktaki arazi daha az etkilenir, çünkü bu türdeki başka tesisler zaten daha yakındadır.",
>>>>>>> feature/language-switch
    "Neighbourhood index":
        "Mahalle endeksi",
    "Neighbourhood":
        "Mahalle",
    "Index":
        "Endeks",
    "Median TL/m²":
        "Medyan TL/m²",
    "The file could not be read: {error}":
        "Dosya okunamadı: {error}",
    "{n} valid listing(s). Location features were added from the local grid.":
        "{n} geçerli ilan. Konum özellikleri yerel ızgaradan eklendi.",
    "Add these listings to the dataset":
        "Bu ilanları veri setine ekle",
    "Missing column(s): {cols}":
        "Eksik sütun(lar): {cols}",
    "**Dots = listings**, coloured by their asking price compared with the model's estimate:":
<<<<<<< HEAD
        "**Noktalar = ilanlar.** Renk, istenen fiyatın modelin tahminine göre durumunu gösterir:",
=======
        "**Noktalar = ilanlar**, istenen fiyatın modelin tahminine göre durumuna göre renklendirildi:",
>>>>>>> feature/language-switch
    "value":
        "değer",
    "Saved. Go to '3 · Update the model' to retrain with the new listings.":
        "Kaydedildi. Yeni ilanlarla yeniden eğitmek için '3 · Modeli güncelle' sekmesine geçin.",
    "{n} point(s) are outside the study area and were skipped.":
        "{n} nokta çalışma alanının dışında olduğu için atlandı.",
    "Apply to the feature grid":
        "Özellik ızgarasına uygula",
    "Feature grid updated. Maps and predictions now use the new distances.":
        "Özellik ızgarası güncellendi. Haritalar ve tahminler artık yeni mesafeleri kullanıyor.",
    "New facility":
        "Yeni tesis",
    "Price index (median = 100)":
        "Fiyat endeksi (medyan = 100)",
    "Study area (outline)":
        "Çalışma alanı (dış çizgi)",
    "Study area boundary":
        "Çalışma alanı sınırı",
<<<<<<< HEAD
=======
    "Verdict":
        "Karar",
>>>>>>> feature/language-switch
    "A GIS and ML-Based Land Parcel Valuation System for Decision Support":
        "Karar Desteği için CBS ve Makine Öğrenmesi Tabanlı Arazi Parseli Değerleme Sistemi",
    "Gölbaşı District, Ankara, Türkiye":
        "Gölbaşı İlçesi, Ankara, Türkiye",
    "The values shown are model estimates for guidance only. They are not an official appraisal and do not replace a valuation report prepared by a licensed (SPK-licensed) real-estate valuation expert.":
        "Gösterilen değerler yalnızca yol gösterme amaçlı model tahminleridir. Resmi bir ekspertiz değildir ve SPK lisanslı bir gayrimenkul değerleme uzmanının hazırladığı değerleme raporunun yerini tutmaz.",
    "Residential":
        "Konut",
    "Commercial":
        "Ticari",
    "Residential + Commercial":
        "Konut + Ticari",
    "Villa":
        "Villa",
    "Industrial":
        "Sanayi",
    "Field":
        "Tarla",
    "Vineyard / Garden":
        "Bağ / Bahçe",
    "Tourism":
        "Turizm",
    "Other":
        "Diğer",
    "Separate Parcel":
        "Müstakil Parsel",
    "Shared Title":
        "Hisseli Tapu",
    "Allocation":
        "Tahsis",
    "Possession":
        "Zilliyet",
    "Owner":
        "Sahibinden",
    "Real Estate Office":
        "Emlak Ofisinden",
    "Construction Company":
        "İnşaat Firmasından",
    "Bank":
        "Bankadan",
    "Underpriced":
        "Ucuz",
    "Fair":
        "Adil",
    "Overpriced":
        "Pahalı",
    "unknown":
        "bilinmiyor",
    "None":
        "Yok",
    "Select an existing listing":
        "Mevcut bir ilanı seç",
    "Enter a new parcel":
        "Yeni bir parsel gir",
    "Grid cell (30 m)":
        "Izgara hücresi (30 m)",
    "Neighbourhood (mahalle)":
        "Mahalle",
    "Before":
        "Önce",
    "After":
        "Sonra",
    "None (works offline)":
        "Yok (çevrimdışı çalışır)",
    "OpenStreetMap":
        "OpenStreetMap",
    "Light grey (Esri)":
        "Açık gri (Esri)",
    "Topographic (Esri)":
        "Topoğrafik (Esri)",
    "Satellite (Esri)":
        "Uydu (Esri)",
    "< 70 (much lower)":
<<<<<<< HEAD
        "< 70 (çok daha ucuz)",
    "70-90 (lower)":
        "70-90 (daha ucuz)",
    "90-110 (typical)":
        "90-110 (tipik)",
    "110-130 (higher)":
        "110-130 (daha pahalı)",
    "130-160 (much higher)":
        "130-160 (çok daha pahalı)",
    "> 160 (premium)":
        "> 160 (en pahalı)",
=======
        "< 70 (çok daha düşük)",
    "70-90 (lower)":
        "70-90 (düşük)",
    "90-110 (typical)":
        "90-110 (tipik)",
    "110-130 (higher)":
        "110-130 (yüksek)",
    "130-160 (much higher)":
        "130-160 (çok daha yüksek)",
    "> 160 (premium)":
        "> 160 (en yüksek)",
>>>>>>> feature/language-switch
    "Metro / rail station":
        "Metro / raylı sistem istasyonu",
    "Park / green area":
        "Park / yeşil alan",
    "School":
        "Okul",
    "Hospital":
        "Hastane",
    "Main road":
        "Ana yol",
    "Fair-price check":
        "Adil fiyat kontrolü",
    "Search listings":
        "İlan arama",
    "Scenarios":
        "Senaryolar",
    "Price index map":
        "Fiyat endeksi haritası",
    "Upload data & update model":
        "Veri yükleme ve model güncelleme",
    "Model performance":
        "Model performansı",
    "Downloads":
        "İndirmeler",
    "About & data sources":
        "Hakkında ve veri kaynakları",
    "TL/m²":
        "TL/m²",
    "Gabari":
        "Gabari",
    "Zoning (imar durumu)":
        "İmar durumu",
    "Title deed (tapu durumu)":
        "Tapu durumu",
    "Standard parcel":
        "Standart parsel",
    "Underpriced / Fair / Overpriced":
        "Ucuz / Adil / Pahalı",
    "Spatial cross-validation":
        "Mekânsal çapraz doğrulama",
    "R²":
        "R²",
    "Price per square metre: the total price divided by the parcel area.":
        "Metrekare başına fiyat: toplam fiyatın parsel alanına bölümü.",
    "Floor area ratio: how much floor area may be built, as a multiple of the parcel area. KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area in total. More building rights usually make a parcel more valuable. Farmland often has no KAKS.":
        "Kat alanı katsayısı: parsel alanının kaç katı inşaat alanı yapılabileceği. 500 m²'lik parselde KAKS 0,30 toplam 150 m² inşaat alanına izin verir. Yapılaşma hakkı arttıkça parsel genellikle daha değerli olur. Tarlalarda çoğu zaman KAKS yoktur.",
    "The maximum building height in metres allowed by the zoning plan.":
        "İmar planının izin verdiği en yüksek bina yüksekliği (metre).",
    "What the parcel may be used for under the zoning plan: housing, commerce, villas, farming and so on.":
        "Parselin imar planına göre ne için kullanılabileceği: konut, ticaret, villa, tarım vb.",
    "Separate parcel: the whole parcel has its own title. Shared title (hisseli): several owners share one title, which usually lowers the price per m².":
        "Müstakil parsel: parselin tamamının kendi tapusu vardır. Hisseli tapu: birkaç malik tek bir tapuyu paylaşır; bu genellikle m² fiyatını düşürür.",
    "A 500 m² residential parcel with KAKS 0.30 and a 6.5 m height limit, sold by its owner. The maps value this same parcel everywhere, so only the location changes the value.":
        "Sahibinden satılan, KAKS 0,30 ve 6,5 m yükseklik sınırı olan 500 m²'lik bir konut parseli. Haritalar her yerde bu aynı parseli değerler, böylece değeri yalnızca konum değiştirir.",
    "The value of a location compared with a typical location in Gölbaşı. 100 = the district median, 150 = 50 % above it, 70 = 30 % below it.":
        "Bir konumun değerinin Gölbaşı'ndaki tipik bir konuma göre durumu. 100 = ilçe medyanı, 150 = medyanın %50 üstü, 70 = %30 altı.",
    "The asking price compared with the model's estimate for the same parcel. Within ±15 % = Fair; more than 15 % below = Underpriced (a possible bargain); more than 15 % above = Overpriced.":
        "Aynı parsel için istenen fiyatın modelin tahminiyle karşılaştırması. ±%15 içinde = Adil; %15'ten fazla aşağıda = Ucuz (fırsat olabilir); %15'ten fazla yukarıda = Pahalı.",
    "The model is tested on areas (2 km blocks) that it never saw during training, so the accuracy is not inflated by similar listings next door.":
        "Model, eğitimde hiç görmediği alanlarda (2 km'lik bloklar) test edilir; böylece doğruluk yan yana duran benzer ilanlar yüzünden şişmez.",
    "The share of the differences in price that the model explains: 1 = perfect, 0 = no better than always guessing the average.":
        "Fiyat farklarının modelce açıklanan payı: 1 = kusursuz, 0 = her zaman ortalamayı tahmin etmekten daha iyi değil.",
    "Asking price (TL)":
        "İstenen fiyat (TL)",
    "Asking price (TL/m²)":
        "İstenen fiyat (TL/m²)",
    "Model estimate (TL/m²)":
        "Model tahmini (TL/m²)",
    "Date recorded":
        "Kayıt tarihi",
    "Distance (m)":
        "Mesafe (m)",
    "Asking / estimate (%)":
<<<<<<< HEAD
        "İstenen / tahmini (%)",
=======
        "İstenen / tahmin (%)",
>>>>>>> feature/language-switch
    "*Listings*: \"Satılık Arsa\" listings collected manually from publicly visible real-estate listings by the group members (price, m², zoning, KAKS/emsal, gabari, title deed, listed by, parcel-centroid coordinates). Label: `unit_tl_m2 = price_tl / area_m2`. Listing numbers and URLs are kept only in the private report appendix.":
        "*İlanlar*: grup üyelerinin herkese açık emlak ilanlarından elle topladığı \"Satılık Arsa\" ilanları (fiyat, m², imar durumu, KAKS/emsal, gabari, tapu durumu, kimden, parsel merkezi koordinatları). Etiket: `unit_tl_m2 = price_tl / area_m2`. İlan numaraları ve bağlantılar yalnızca raporun gizli ekinde tutulur.",
    "*Remote-sensing features*: Sentinel-2 (NDVI, NDBI, MNDWI), VIIRS night lights, elevation and slope, land cover / built-up share and change, prepared once in Google Earth Engine and stored on this backend.":
        "*Uzaktan algılama özellikleri*: Sentinel-2 (NDVI, NDBI, MNDWI), VIIRS gece ışıkları, yükseklik ve eğim, arazi örtüsü / yapılaşmış alan oranı ve değişimi; Google Earth Engine'de bir kez hazırlanıp bu sunucuda saklandı.",
    "*Accessibility features*: distances to the city centre, main roads, public transport, schools, hospitals, parks and water from OpenStreetMap, computed once and stored on this backend.":
        "*Erişilebilirlik özellikleri*: OpenStreetMap'ten şehir merkezine, ana yollara, toplu taşımaya, okullara, hastanelere, parklara ve suya olan mesafeler; bir kez hesaplanıp bu sunucuda saklandı.",
    "Models: Random Forest, Extra Trees, XGBoost and LightGBM on log(TL/m²); random-search hyper-parameter tuning; evaluation with spatial block cross-validation (R², RMSE in TL/m²) and held-out spatial blocks; SHAP explanations.":
        "Modeller: log(TL/m²) üzerinde Random Forest, Extra Trees, XGBoost ve LightGBM; rastgele aramayla hiperparametre ayarı; mekânsal blok çapraz doğrulama (R², TL/m² cinsinden RMSE) ve ayrılmış mekânsal bloklarla değerlendirme; SHAP açıklamaları.",
    "Value map: the best model predicts a standard parcel in every ~{res} m grid cell; the price index is 100 × value / study-area median.":
        "Değer haritası: en iyi model, standart bir parseli yaklaşık {res} m'lik her ızgara hücresinde tahmin eder; fiyat endeksi 100 × değer / çalışma alanı medyanıdır.",
    "Fair-price check: asking price vs predicted value; within ±{band} = fair.":
        "Adil fiyat kontrolü: istenen fiyat ile tahmini değerin karşılaştırması; ±{band} içinde = adil.",
    "**Standalone backend**: the trained model, the data and all processing (upload, validation, feature computation, retraining, prediction and map generation) run on this application's own server. No Google Earth Engine, Google Maps or other data API is called while the application runs. The background map is optional; choose \"None\" in the sidebar and the system still works.":
        "**Bağımsız sunucu**: eğitilmiş model, veriler ve tüm işlemler (yükleme, doğrulama, özellik hesaplama, yeniden eğitim, tahmin ve harita üretimi) bu uygulamanın kendi sunucusunda çalışır. Uygulama çalışırken Google Earth Engine, Google Maps veya başka bir veri API'si çağrılmaz. Altlık harita isteğe bağlıdır; kenar çubuğunda \"Yok\" seçildiğinde de sistem çalışır.",
    "Default vs tuned parameters":
        "Varsayılan ve ayarlanmış parametreler",
    "Observed vs predicted (out-of-fold)":
        "Gözlenen ve tahmin edilen (katlama dışı)",
    "Spatial CV folds":
        "Mekânsal CV katlamaları",
    "Residual map":
        "Artık haritası",
    "SHAP summary":
        "SHAP özeti",
    "SHAP importance":
        "SHAP önem düzeyi",
    "Current model, spatial CV (old data)":
        "Mevcut model, mekânsal CV (eski veri)",
    "Current model on the new listings":
        "Mevcut modelin yeni ilanlardaki başarısı",
    "Updated model, spatial CV (old + new data)":
        "Güncellenmiş model, mekânsal CV (eski + yeni veri)",
    "evaluation":
        "değerlendirme",
    "RMSE (TL/m²)":
        "RMSE (TL/m²)",
    "MAE (TL/m²)":
        "MAE (TL/m²)",
    "MAPE (%)":
        "MAPE (%)",
    "version":
        "sürüm",
    "model":
        "model",
    "trained_at":
        "eğitim tarihi",
    "n_train":
<<<<<<< HEAD
        "eğitim ilanı sayısı",
=======
        "eğitim ilanı",
>>>>>>> feature/language-switch
    "spatial CV R²":
        "mekânsal CV R²",
    "spatial CV RMSE":
        "mekânsal CV RMSE",
    "notes":
        "notlar",
    "parameters":
        "parametreler",
    "CV_R2":
<<<<<<< HEAD
        "CV R²",
    "CV_RMSE_TL_m2":
        "CV RMSE (TL/m²)",
    "CV_MAE_TL_m2":
        "CV MAE (TL/m²)",
    "CV_MAPE_pct":
        "CV MAPE (%)",
    "CV_R2_log":
        "CV R² (log)",
    "Test_R2":
        "Test R²",
    "Test_R2_log":
        "Test R² (log)",
    "Test_RMSE_TL_m2":
        "Test RMSE (TL/m²)",
=======
        "CV_R2",
    "CV_RMSE_TL_m2":
        "CV_RMSE_TL_m2",
    "CV_MAE_TL_m2":
        "CV_MAE_TL_m2",
    "CV_MAPE_pct":
        "CV_MAPE_pct",
    "CV_R2_log":
        "CV_R2_log",
    "Test_R2":
        "Test_R2",
    "Test_R2_log":
        "Test_R2_log",
    "Test_RMSE_TL_m2":
        "Test_RMSE_TL_m2",
>>>>>>> feature/language-switch
    "note":
        "not",
    "default":
        "varsayılan",
    "tuned":
        "ayarlanmış",
    "baseline (default parameters)":
        "temel (varsayılan parametreler)",
    "best of random search":
        "rastgele aramanın en iyisi",
    "Its asking price is **{pct} above** the model's estimate, so it is classed as **{cls}**.":
        "İstenen fiyatı modelin tahmininin **{pct} üzerinde**, bu yüzden **{cls}** sınıfında.",
    "Its asking price is **{pct} below** the model's estimate, so it is classed as **{cls}**.":
        "İstenen fiyatı modelin tahmininin **{pct} altında**, bu yüzden **{cls}** sınıfında.",
    "What this page does:":
        "Bu sayfa ne yapar:",
    "Web GIS decision support · land value":
        "Web CBS karar desteği · arsa değeri",
    "CME434 Geographic Information Systems, Karabük University":
        "CME434 Coğrafi Bilgi Sistemleri, Karabük Üniversitesi",
    "Gölbaşı Land Value":
        "Gölbaşı Arsa Değeri",
<<<<<<< HEAD
<<<<<<< HEAD
=======
>>>>>>> ui/clearer-scenario-texts
    "1 to 3 km away":
        "1-3 km uzakta",
    "Area that changes":
        "Değeri değişen alan",
    "Average change in value of the land 1 to 3 km from the new facility.":
        "Yeni tesise 1 ile 3 km uzaklıktaki arazinin değerindeki ortalama değişim.",
    "Average change in value of the land up to 1 km from the new facility.":
        "Yeni tesise 1 km'ye kadar uzaklıktaki arazinin değerindeki ortalama değişim.",
    "Change the **building rights (KAKS / emsal)** or the **zoning** of one parcel and see its new value. KAKS 0.30 on a 500 m² parcel allows 150 m² of floor area.":
        "Bir parselin **yapılaşma hakkını (KAKS / emsal)** veya **imar durumunu** değiştirin ve yeni değerini görün. 500 m²'lik parselde KAKS 0,30, 150 m² inşaat alanı demektir.",
    "Choose a facility, **click the map** where it would be built, then press **Run scenario**. Green = land becomes more valuable, red = less valuable.":
        "Bir tesis seçin, yapılacağı yere **haritada tıklayın**, sonra **Senaryoyu çalıştır** düğmesine basın. Yeşil = arazi değerlenir, kırmızı = değer kaybeder.",
    "Compare the value today with the value after the change.":
        "Bugünkü değeri değişiklikten sonraki değerle karşılaştırın.",
    "Difference for the whole parcel":
        "Parselin tamamı için fark",
    "Green = more valuable, red = less valuable.":
        "Yeşil = daha değerli, kırmızı = daha az değerli.",
    "KAKS everywhere":
        "Her yerde KAKS",
    "Land within 1 km of the new {kind} would be worth about <b>{chg} less</b> on average.":
        "Yeni {kind} yapılırsa 1 km içindeki arazinin değeri ortalama <b>{chg} düşer</b>.",
    "Land within 1 km of the new {kind} would be worth about <b>{chg} more</b> on average.":
        "Yeni {kind} yapılırsa 1 km içindeki arazinin değeri ortalama <b>{chg} artar</b>.",
    "Land within 1 km of the new {kind} would keep about the same value.":
        "Yeni {kind} yapılırsa 1 km içindeki arazinin değeri hemen hemen aynı kalır.",
    "Make the change.":
        "Değişikliği yapın.",
    "Most affected spot":
        "En çok etkilenen nokta",
    "New facility nearby":
        "Yakına yeni tesis",
    "One parcel: KAKS or zoning":
        "Tek parsel: KAKS veya imar",
    "Parcel location: {lat} N, {lon} E. To use another place, click it on the 'Map & valuation' page.":
        "Parsel konumu: {lat} K, {lon} D. Başka bir yer için 'Harita ve değerleme' sayfasında o yere tıklayın.",
    "Places for which the new facility would be the closest one of its kind.":
        "Yeni tesisin, türünün en yakını olacağı yerler.",
    "Places that would now be closer to this kind of facility are valued again. Places that already have one closer do not change.":
        "Bu tür bir tesise artık daha yakın olacak yerler yeniden değerlenir. Yakınında zaten bir tane olan yerler değişmez.",
    "Same place and zoning, only the KAKS changes.":
        "Aynı yer ve imar durumu, yalnızca KAKS değişiyor.",
    "See how land values would change if something new were built nearby, or if the building rights (KAKS / emsal) or the zoning changed.":
        "Yakına yeni bir şey yapılırsa ya da yapılaşma hakkı (KAKS / emsal) veya imar durumu değişirse arsa değerlerinin nasıl değişeceğini görün.",
    "Show the change for the whole district":
        "Tüm ilçe için değişimi göster",
    "The biggest change at a single place on the map.":
        "Haritadaki tek bir noktada görülen en büyük değişim.",
    "The model learned from listing prices. A change here shows a pattern in those prices, not a proven cause.":
        "Model ilan fiyatlarından öğrendi. Buradaki değişim bu fiyatlardaki bir eğilimi gösterir, kanıtlanmış bir neden-sonuç değildir.",
    "There is already a {kind} closer to every place, so this new one changes nothing. Try a place far from the existing ones.":
        "Her yerin daha yakınında zaten bir {kind} var, bu yüzden yenisi hiçbir şeyi değiştirmiyor. Mevcutlardan uzak bir yer deneyin.",
    "Typical value at KAKS {k}":
        "KAKS {k} ile tipik değer",
    "Value after the change":
        "Değişiklikten sonraki değer",
    "Value today":
        "Bugünkü değer",
    "What if the plan allowed the same KAKS everywhere? Pick a KAKS and see how the whole value map would change.":
        "Plan her yerde aynı KAKS'a izin verseydi ne olurdu? Bir KAKS seçin ve tüm değer haritasının nasıl değişeceğini görün.",
    "Where the line is flat, the listings had no such KAKS, so the model cannot tell the difference there.":
        "Çizginin düz olduğu yerlerde ilanlarda bu KAKS değerleri yoktu, bu yüzden model orada fark göremez.",
    "Whole district: KAKS":
        "Tüm ilçe: KAKS",
    "With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to <b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} less</b>.":
        "KAKS <b>{kaks}</b> ve <b>{zoning}</b> imarıyla değer {base} yerine <b>{after} TL/m²</b> olur. Parselin tamamı <b>{gain} daha az</b> eder.",
    "With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value goes from {base} to <b>{after} TL/m²</b>. The whole parcel would be worth <b>{gain} more</b>.":
        "KAKS <b>{kaks}</b> ve <b>{zoning}</b> imarıyla değer {base} yerine <b>{after} TL/m²</b> olur. Parselin tamamı <b>{gain} daha fazla</b> eder.",
    "With KAKS <b>{kaks}</b> and <b>{zoning}</b> zoning the value stays at about <b>{after} TL/m²</b>.":
        "KAKS <b>{kaks}</b> ve <b>{zoning}</b> imarıyla değer yaklaşık <b>{after} TL/m²</b> olarak kalır.",
    "With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} less</b>.":
        "Her yerde KAKS {k} olsaydı tipik bir parselin değeri yaklaşık <b>{chg} düşerdi</b>.",
    "With KAKS {k} everywhere, a typical parcel would be worth about <b>{chg} more</b>.":
        "Her yerde KAKS {k} olsaydı tipik bir parselin değeri yaklaşık <b>{chg} artardı</b>.",
    "With KAKS {k} everywhere, a typical parcel would keep about the same value.":
        "Her yerde KAKS {k} olsaydı tipik bir parselin değeri hemen hemen aynı kalırdı.",
    "Within 1 km":
        "1 km içinde",
    "with the details above":
        "yukarıdaki bilgilerle",
    "{area} m²":
        "{area} m²",
    "{chg} compared with today (KAKS {k})":
        "bugüne göre {chg} (KAKS {k})",
<<<<<<< HEAD
=======
>>>>>>> feature/language-switch
=======
>>>>>>> ui/clearer-scenario-texts
}

# Validation messages from src/ (English there), as (regular expression, Turkish
# text with {0}, {1}, ... for the groups).
MESSAGE_PATTERNS: list[tuple[str, str]] = [
    (r"Missing required column\(s\): (.*)\. Required: (.*)\. Download the template to see the format\.",
     "Eksik zorunlu sütun(lar): {0}. Zorunlu sütunlar: {1}. Biçimi görmek için şablonu indirin."),
    (r"The file has no rows\.", "Dosyada hiç satır yok."),
    (r"Too many rows \((\d+)\); the limit is (\d+)\.", "Çok fazla satır ({0}); sınır {1}."),
    (r"'(.*)' is empty or not a number \(rows (.*)\)", "'{0}' boş veya sayı değil (satırlar {1})"),
    (r"Coordinates out of range; use decimal degrees \(WGS84, EPSG:4326\) \(rows (.*)\)",
     "Koordinatlar aralık dışında; ondalık derece kullanın (WGS84, EPSG:4326) (satırlar {0})"),
    (r"Some rows look like latitude and longitude are swapped\.",
     "Bazı satırlarda enlem ve boylam yer değiştirmiş görünüyor."),
    (r"Point is outside the study area \(rows (.*)\)", "Nokta çalışma alanının dışında (satırlar {0})"),
    (r"'price_tl' must be greater than 0 \(rows (.*)\)", "'price_tl' 0'dan büyük olmalı (satırlar {0})"),
    (r"'area_m2' must be between (\S+) and (\S+) \(rows (.*)\)",
     "'area_m2' {0} ile {1} arasında olmalı (satırlar {2})"),
    (r"Unit price \(price_tl / area_m2\) outside the plausible range (\S+)-(\S+) TL/m² \(rows (.*)\)",
     "Birim fiyat (price_tl / area_m2) makul aralığın ({0}-{1} TL/m²) dışında (satırlar {2})"),
    (r"Unknown zoning value\(s\) (.*) were mapped to 'Other'\. Allowed: (.*)\.",
     "Bilinmeyen imar değer(ler)i {0} 'Other' (Diğer) olarak alındı. İzin verilenler: {1}."),
    (r"(\d+) duplicate row\(s\) were removed\.", "{0} yinelenen satır silindi."),
    (r"Private column\(s\) (.*) were removed and are not stored\.",
     "Gizli sütun(lar) {0} silindi ve saklanmıyor."),
    (r"(\d+) row\(s\) with errors were skipped; (\d+) valid row\(s\) remain\.",
     "Hatalı {0} satır atlandı; {1} geçerli satır kaldı."),
    (r"Unknown facility type '(.*)' \(allowed: (.*)\); row skipped\.",
     "Bilinmeyen tesis türü '{0}' (izin verilenler: {1}); satır atlandı."),
]
