"""Invented examples only. No bank exports or real transaction records."""

GROUPS = {
 'food': {
  'ru':'продукты в супермаркете|молоко хлеб и яйца|овощи на рынке|обед в столовой|ужин в кафе|покупка фруктов',
  'uz':'do‘kondan oziq ovqat|sut non tuxum|bozordan sabzavotlar|oshxonada tushlik|kafeda kechki ovqat|mevalar xaridi',
  'en':'groceries at supermarket|milk bread and eggs|vegetables at market|lunch at canteen|dinner at cafe|fresh fruit shopping',
  'es':'alimentos del supermercado|leche pan huevos|verduras del mercado|almuerzo en comedor|cena en cafetería|compra de frutas',
  'de':'Lebensmittel im Supermarkt|Milch Brot Eier|Gemüse vom Markt|Mittagessen in Kantine|Abendessen im Café|frisches Obst kaufen',
 },
 'transport': {
  'ru':'такси до аэропорта|проезд в автобусе|билет на поезд|поездка на метро|бензин на заправке|парковка автомобиля',
  'uz':'aeroportga taksi|avtobus yo‘l haqi|poyezd chiptasi|metroda safar|shoxobchadan benzin|avtomobil turargohi',
  'en':'taxi to airport|bus fare|train ticket|metro journey|petrol at gas station|car parking',
  'es':'taxi al aeropuerto|billete de autobús|billete de tren|viaje en metro|gasolina en estación|aparcamiento del coche',
  'de':'Taxi zum Flughafen|Busfahrkarte|Zugticket|Fahrt mit U-Bahn|Benzin an Tankstelle|Auto parken',
 },
 'housing': {
  'ru':'аренда квартиры|коммунальные услуги|счёт за электричество|счёт за воду|интернет дома|ремонт жилья',
  'uz':'kvartira ijarasi|kommunal xizmatlar|elektr to‘lovi|suv uchun hisob|uy interneti|uy ta’mirlash',
  'en':'apartment rent|utility bills|electricity bill|water bill|home internet|housing repair',
  'es':'alquiler del piso|servicios del hogar|factura de electricidad|factura de agua|internet de casa|reparación de vivienda',
  'de':'Wohnungsmiete|Nebenkosten|Stromrechnung|Wasserrechnung|Internet zu Hause|Wohnungsreparatur',
 },
 'entertainment': {
  'ru':'билеты в кино|концерт любимой группы|покупка видеоигры|абонемент в боулинг|посещение музея|спектакль в театре',
  'uz':'kinoga chipta|sevimli guruh konserti|video o‘yin xaridi|bouling abonementi|muzeyga tashrif|teatr tomoshasi',
  'en':'cinema tickets|favourite band concert|video game purchase|bowling session|museum visit|theatre show',
  'es':'entradas de cine|concierto de música|compra de videojuego|sesión de bolos|visita al museo|obra de teatro',
  'de':'Kinokarten|Konzert der Lieblingsband|Videospiel kaufen|Bowling spielen|Museumsbesuch|Theatervorstellung',
 },
 'health': {
  'ru':'лекарства в аптеке|приём у врача|лечение у стоматолога|анализ крови|медицинское обследование|очки для зрения',
  'uz':'dorixonadan dori|shifokor qabuli|tish shifokori davolashi|qon tahlili|tibbiy ko‘rik|ko‘zoynak xaridi',
  'en':'medicine at pharmacy|doctor appointment|dentist treatment|blood test|medical examination|prescription glasses',
  'es':'medicinas en farmacia|consulta del médico|tratamiento dental|análisis de sangre|examen médico|gafas graduadas',
  'de':'Medikamente aus Apotheke|Arzttermin|Zahnbehandlung|Blutuntersuchung|medizinische Untersuchung|Brille vom Optiker',
 },
 'other': {
  'ru':'подарок другу|стрижка в парикмахерской|почтовая посылка|канцелярские принадлежности|новая одежда|ремонт телефона',
  'uz':'do‘stga sovg‘a|sartaroshda soch olish|pochta jo‘natmasi|ish yuritish buyumlari|yangi kiyim|telefon ta’miri',
  'en':'gift for friend|haircut at barber|postal parcel|office stationery|new clothes|phone repair',
  'es':'regalo para amigo|corte de pelo|paquete postal|material de oficina|ropa nueva|reparación del teléfono',
  'de':'Geschenk für Freund|Haarschnitt beim Friseur|Postpaket versenden|Büromaterial|neue Kleidung|Handyreparatur',
 },
}

DEMO_EXAMPLES = [
    {'category':category,'language':language,'note':note}
    for category,languages in GROUPS.items()
    for language,notes in languages.items()
    for note in notes.split('|')
]
