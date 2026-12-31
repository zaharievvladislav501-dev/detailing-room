/* Car recognition for the price estimate.
   recognize('Mercedes G 63 AMG 2019') → { make, model, size, tier, year, suv, label }
   size: small | mid | large | van      tier: std | premium | sport | luxury
   suv: SUV, crossover or pickup (the tyre price list has its own prices for them)
   The list covers the makes and models common in Bulgaria; anything unknown
   still gets a sensible default and the visitor can correct the size.        */

// [make, aliases, tier, { size: 'Model:alias|alias, ...' }]
// Aliases are matched as whole words; '~' starts a regular expression.
const DB = [
  ['BMW', ['bmw', 'бмв', 'бемве'], 'premium', {
    small: '1 Series:1 series|серия 1|~1[1-4]\\d, Z4:z4, i3:i3',
    mid: '2 Series:2 series|серия 2|~2[1-4]\\d, 3 Series:3 series|серия 3|~3[1-4]\\d, 4 Series:4 series|серия 4|~4[1-4]\\d, 5 Series:5 series|серия 5|~5[1-5]\\d, 6 Series:6 series|серия 6|~6[1-5]\\d, i4:i4, i5:i5, M2:m2, M3:m3, M4:m4, M5:m5, M6:m6',
    large: 'X1:x1, X2:x2, X3:x3, X4:x4, X5:x5, X6:x6, X7:x7, XM:xm, iX:ix, iX3:ix3, 7 Series:7 series|серия 7|~7[3-6]\\d, 8 Series:8 series|серия 8|~8[3-5]\\d, M8:m8, i7:i7',
  }],
  ['Mercedes-Benz', ['mercedes', 'mercedes benz', 'merc', 'мерцедес', 'мерц', 'mb'], 'premium', {
    small: 'A-Class:a class|a klasa|a klasse|~a ?(1[46-9]\\d|2[0-5]\\d|35|45), B-Class:b class|b klasa|~b ?(1[468]\\d|2[0-5]\\d), Smart:smart',
    mid: 'C-Class:c class|c klasa|~c ?(1[468]\\d|2[0-5]\\d|300|32|36|43|55|63), CLA:cla, CLK:clk, CLS:cls, E-Class:e class|e klasa|~e ?(2[0-9]\\d|3[0-5]\\d|4[0-5]\\d|500|53|55|63), SLK:slk, SLC:slc, SL:sl, AMG GT:amg gt, EQE:eqe, EQC:eqc',
    large: 'S-Class:s class|s klasa|~s ?(3[0-5]\\d|4[0-5]\\d|5[0-8]\\d|600|63|65), GLA:gla, GLB:glb, GLC:glc, GLE:gle, GLS:gls, GLK:glk, ML:ml, GL:gl, G-Class:g class|g klasa|g klasse|gelandewagen|~g ?(3[0-5]\\d|500|55|63|65), EQS:eqs, Maybach:maybach, X-Class:x class',
    van: 'V-Class:v class|v klasa|~v ?(2[0-5]\\d|300), Vito:vito, Viano:viano, Sprinter:sprinter, Citan:citan',
  }],
  ['Audi', ['audi', 'ауди'], 'premium', {
    small: 'A1:a1, A2:a2, TT:tt',
    mid: 'A3:a3, A4:a4, A5:a5, A6:a6, A7:a7, S3:s3, S4:s4, S5:s5, S6:s6, S7:s7, RS3:rs3|rs 3, RS4:rs4|rs 4, RS5:rs5|rs 5, RS6:rs6|rs 6, RS7:rs7|rs 7, R8:r8, e-tron GT:e tron gt',
    large: 'A8:a8, S8:s8, Q2:q2, Q3:q3, Q4:q4, Q5:q5, Q7:q7, Q8:q8, SQ5:sq5, SQ7:sq7, SQ8:sq8, RS Q8:rsq8|rs q8, e-tron:e tron, Allroad:allroad',
  }],
  ['Volkswagen', ['volkswagen', 'vw', 'фолксваген', 'фолцваген'], 'std', {
    small: 'Up:up, Polo:polo, Lupo:lupo, Fox:fox, Beetle:beetle|бръмбар',
    mid: 'Golf:golf|голф, Jetta:jetta, Bora:bora, Passat:passat|пасат, Arteon:arteon, Scirocco:scirocco, Eos:eos, Phaeton:phaeton, ID.3:id 3, ID.7:id 7, T-Roc:t roc, Taigo:taigo, T-Cross:t cross',
    large: 'Tiguan:tiguan, Touareg:touareg, Atlas:atlas|teramont, ID.4:id 4, ID.5:id 5, Amarok:amarok, Touran:touran, Sharan:sharan',
    van: 'Transporter:transporter|t4|t5|t6|t7, Multivan:multivan, Caravelle:caravelle, California:california, Caddy:caddy, Crafter:crafter, ID. Buzz:id buzz|buzz',
  }],
  ['Porsche', ['porsche', 'порше'], 'sport', {
    mid: '911:911|carrera, 718:718|cayman|boxster, Panamera:panamera, Taycan:taycan',
    large: 'Cayenne:cayenne|каен, Macan:macan',
  }],
  ['Skoda', ['skoda', 'škoda', 'шкода'], 'std', {
    small: 'Citigo:citigo, Fabia:fabia',
    mid: 'Rapid:rapid, Scala:scala, Octavia:octavia|октавия, Superb:superb|суперб, Kamiq:kamiq, Roomster:roomster, Yeti:yeti',
    large: 'Karoq:karoq, Kodiaq:kodiaq, Enyaq:enyaq',
  }],
  ['Seat', ['seat', 'сеат'], 'std', { small: 'Mii:mii, Ibiza:ibiza, Arona:arona', mid: 'Leon:leon, Toledo:toledo, Altea:altea, Exeo:exeo', large: 'Ateca:ateca, Tarraco:tarraco, Alhambra:alhambra' }],
  ['Cupra', ['cupra'], 'sport', { mid: 'Leon:leon, Born:born, Formentor:formentor', large: 'Ateca:ateca, Tavascan:tavascan' }],
  ['Opel', ['opel', 'опел'], 'std', {
    small: 'Corsa:corsa, Adam:adam, Agila:agila, Karl:karl',
    mid: 'Astra:astra, Vectra:vectra, Insignia:insignia, Meriva:meriva, Zafira:zafira, Crossland:crossland, Mokka:mokka',
    large: 'Grandland:grandland, Antara:antara, Frontera:frontera',
    van: 'Vivaro:vivaro, Movano:movano, Combo:combo',
  }],
  ['Ford', ['ford', 'форд'], 'std', {
    small: 'Ka:ka, Fiesta:fiesta, Puma:puma, EcoSport:ecosport',
    mid: 'Focus:focus, Mondeo:mondeo, C-Max:c max, Mustang:mustang, Kuga:kuga, S-Max:s max',
    large: 'Galaxy:galaxy, Edge:edge, Explorer:explorer, Ranger:ranger, Mustang Mach-E:mach e, F-150:f 150|f150, Bronco:bronco',
    van: 'Transit:transit, Tourneo:tourneo, Custom:custom',
  }],
  ['Renault', ['renault', 'рено'], 'std', {
    small: 'Twingo:twingo, Clio:clio, Zoe:zoe, Captur:captur',
    mid: 'Megane:megane|меган, Laguna:laguna, Scenic:scenic, Talisman:talisman, Arkana:arkana, Austral:austral',
    large: 'Koleos:koleos, Espace:espace',
    van: 'Trafic:trafic, Master:master, Kangoo:kangoo',
  }],
  ['Dacia', ['dacia', 'дачия'], 'std', { small: 'Sandero:sandero, Spring:spring', mid: 'Logan:logan, Jogger:jogger', large: 'Duster:duster, Bigster:bigster', van: 'Dokker:dokker, Lodgy:lodgy' }],
  ['Peugeot', ['peugeot', 'пежо'], 'std', {
    small: '107:107, 108:108, 206:206, 207:207, 208:208, 2008:2008',
    mid: '307:307, 308:308, 407:407, 408:408, 508:508, 3008:3008',
    large: '5008:5008, 607:607',
    van: 'Partner:partner, Expert:expert, Boxer:boxer, Rifter:rifter, Traveller:traveller',
  }],
  ['Citroen', ['citroen', 'citroën', 'ситроен'], 'std', {
    small: 'C1:c1, C2:c2, C3:c3, DS3:ds3',
    mid: 'C4:c4, C5:c5, Xsara:xsara, Picasso:picasso, C5 Aircross:c5 aircross',
    van: 'Berlingo:berlingo, Jumpy:jumpy, Jumper:jumper, SpaceTourer:spacetourer',
  }],
  ['Fiat', ['fiat', 'фиат'], 'std', { small: '500:500, Panda:panda, Punto:punto, Seicento:seicento', mid: 'Tipo:tipo, Bravo:bravo, Stilo:stilo, 500X:500x, 500L:500l', van: 'Doblo:doblo, Ducato:ducato, Scudo:scudo, Talento:talento' }],
  ['Alfa Romeo', ['alfa romeo', 'alfa', 'алфа'], 'premium', { mid: 'Giulietta:giulietta, Giulia:giulia, 159:159, 147:147, Mito:mito, Brera:brera', large: 'Stelvio:stelvio, Tonale:tonale' }],
  ['Toyota', ['toyota', 'тойота'], 'std', {
    small: 'Aygo:aygo, Yaris:yaris, iQ:iq',
    mid: 'Corolla:corolla|королa|корола, Auris:auris, Avensis:avensis, Camry:camry, Prius:prius, C-HR:c hr|chr, GR86:gr86, Supra:supra',
    large: 'RAV4:rav4|rav 4, Land Cruiser:land cruiser|landcruiser, Highlander:highlander, Hilux:hilux, bZ4X:bz4x',
    van: 'Proace:proace, Hiace:hiace',
  }],
  ['Lexus', ['lexus', 'лексус'], 'premium', { mid: 'IS:is, ES:es, CT:ct, GS:gs, RC:rc, UX:ux', large: 'NX:nx, RX:rx, LX:lx, GX:gx, LS:ls, RZ:rz' }],
  ['Honda', ['honda', 'хонда'], 'std', { small: 'Jazz:jazz, HR-V:hr v', mid: 'Civic:civic, Accord:accord, Insight:insight', large: 'CR-V:cr v|crv, ZR-V:zr v' }],
  ['Mazda', ['mazda', 'мазда'], 'std', { small: 'Mazda2:2|mazda2, MX-5:mx 5|mx5', mid: 'Mazda3:3|mazda3, Mazda6:6|mazda6, CX-3:cx 3, CX-30:cx 30', large: 'CX-5:cx 5, CX-60:cx 60, CX-7:cx 7, CX-9:cx 9' }],
  ['Nissan', ['nissan', 'нисан'], 'std', { small: 'Micra:micra, Note:note, Juke:juke', mid: 'Almera:almera, Primera:primera, Leaf:leaf, Qashqai:qashqai|кашкай, 370Z:370z', large: 'X-Trail:x trail, Murano:murano, Navara:navara, Pathfinder:pathfinder, Patrol:patrol, GT-R:gt r|gtr', van: 'Primastar:primastar, NV200:nv200' }],
  ['Mitsubishi', ['mitsubishi', 'мицубиши'], 'std', { small: 'Colt:colt, Space Star:space star', mid: 'Lancer:lancer, ASX:asx, Eclipse Cross:eclipse cross', large: 'Outlander:outlander, Pajero:pajero, L200:l200' }],
  ['Subaru', ['subaru', 'субару'], 'std', { mid: 'Impreza:impreza, Legacy:legacy, XV:xv, BRZ:brz, WRX:wrx', large: 'Forester:forester, Outback:outback' }],
  ['Suzuki', ['suzuki', 'сузуки'], 'std', { small: 'Swift:swift, Ignis:ignis, Alto:alto, Jimny:jimny, Splash:splash', mid: 'SX4:sx4, Vitara:vitara, S-Cross:s cross' }],
  ['Hyundai', ['hyundai', 'хюндай', 'хендай'], 'std', { small: 'i10:i10, i20:i20, Getz:getz', mid: 'i30:i30, i40:i40, Elantra:elantra, Kona:kona, Ioniq:ioniq', large: 'Tucson:tucson, Santa Fe:santa fe, Ioniq 5:ioniq 5, Ioniq 6:ioniq 6, ix35:ix35', van: 'H-1:h1|h 1, Staria:staria' }],
  ['Kia', ['kia', 'киа'], 'std', { small: 'Picanto:picanto, Rio:rio, Stonic:stonic', mid: 'Ceed:ceed|cee d, Optima:optima, Niro:niro, XCeed:xceed, Stinger:stinger, EV6:ev6', large: 'Sportage:sportage, Sorento:sorento, EV9:ev9', van: 'Carnival:carnival' }],
  ['Volvo', ['volvo', 'волво'], 'premium', { mid: 'S40:s40, V40:v40, S60:s60, V60:v60, S80:s80, S90:s90, V90:v90, C30:c30, XC40:xc40, EX30:ex30', large: 'XC60:xc60, XC70:xc70, XC90:xc90, EX90:ex90' }],
  ['Land Rover', ['land rover', 'landrover', 'ленд ровър'], 'premium', { large: 'Range Rover:range rover|рейндж, Range Rover Sport:range rover sport, Velar:velar, Evoque:evoque, Discovery:discovery, Defender:defender, Freelander:freelander' }],
  ['Jaguar', ['jaguar', 'ягуар'], 'premium', { mid: 'XE:xe, XF:xf, F-Type:f type, E-Pace:e pace', large: 'XJ:xj, F-Pace:f pace, I-Pace:i pace' }],
  ['Mini', ['mini', 'мини'], 'premium', { small: 'Cooper:cooper|one|hatch|3 door|5 door, Clubman:clubman, Cabrio:cabrio, Countryman:countryman, Paceman:paceman' }],
  ['Tesla', ['tesla', 'тесла'], 'premium', { mid: 'Model 3:model 3, Model S:model s', large: 'Model X:model x, Model Y:model y, Cybertruck:cybertruck' }],
  ['Jeep', ['jeep', 'джип'], 'std', { mid: 'Renegade:renegade, Compass:compass, Avenger:avenger', large: 'Cherokee:cherokee, Grand Cherokee:grand cherokee, Wrangler:wrangler, Gladiator:gladiator' }],
  ['Dodge', ['dodge', 'додж'], 'sport', { mid: 'Charger:charger, Challenger:challenger', large: 'Durango:durango, Ram:ram' }],
  ['Chevrolet', ['chevrolet', 'chevy', 'шевролет'], 'std', { small: 'Spark:spark, Aveo:aveo', mid: 'Cruze:cruze, Lacetti:lacetti, Camaro:camaro, Corvette:corvette', large: 'Captiva:captiva, Tahoe:tahoe, Silverado:silverado' }],
  ['Cadillac', ['cadillac'], 'luxury', { large: 'Escalade:escalade, CT6:ct6, XT5:xt5' }],
  ['Infiniti', ['infiniti'], 'premium', { mid: 'Q30:q30, Q50:q50, Q60:q60', large: 'QX50:qx50, QX70:qx70, QX80:qx80' }],
  ['Maserati', ['maserati', 'мазерати'], 'luxury', { mid: 'Ghibli:ghibli, GranTurismo:granturismo, MC20:mc20', large: 'Quattroporte:quattroporte, Levante:levante, Grecale:grecale' }],
  ['Bentley', ['bentley', 'бентли'], 'luxury', { mid: 'Continental:continental', large: 'Bentayga:bentayga, Flying Spur:flying spur, Mulsanne:mulsanne' }],
  ['Rolls-Royce', ['rolls royce', 'rolls', 'ролс ройс'], 'luxury', { large: 'Ghost:ghost, Phantom:phantom, Cullinan:cullinan, Wraith:wraith, Dawn:dawn, Spectre:spectre' }],
  ['Ferrari', ['ferrari', 'ферари'], 'luxury', { mid: 'Roma:roma, 296:296, F8:f8, 488:488, 812:812, SF90:sf90, Portofino:portofino', large: 'Purosangue:purosangue' }],
  ['Lamborghini', ['lamborghini', 'ламборгини'], 'luxury', { mid: 'Huracan:huracan, Aventador:aventador, Revuelto:revuelto', large: 'Urus:urus' }],
  ['Aston Martin', ['aston martin', 'aston'], 'luxury', { mid: 'Vantage:vantage, DB11:db11, DB12:db12, DBS:dbs', large: 'DBX:dbx' }],
  ['McLaren', ['mclaren'], 'luxury', { mid: '570S:570s, 720S:720s, 750S:750s, Artura:artura, GT:gt' }],
  ['Smart', ['smart', 'смарт'], 'std', { small: 'Fortwo:fortwo, Forfour:forfour, #1:1' }],
  ['MG', ['mg'], 'std', { small: 'MG3:3|mg3', mid: 'MG4:4|mg4, MG5:5|mg5, ZS:zs', large: 'HS:hs, Marvel R:marvel' }],
  ['BYD', ['byd'], 'std', { small: 'Dolphin:dolphin', mid: 'Atto 3:atto 3, Seal:seal', large: 'Tang:tang, Han:han, Seal U:seal u' }],
];

// SUVs, crossovers and pickups, whatever their size above: a Qashqai is mid-size, yet its
// tyres go by the SUV list; an S-Class is large, yet it is a car. '*' = every model of the make.
const SUV = {
  BMW: 'X1, X2, X3, X4, X5, X6, X7, XM, iX, iX3',
  'Mercedes-Benz': 'GLA, GLB, GLC, GLE, GLS, GLK, ML, GL, G-Class, EQC, X-Class',
  Audi: 'Q2, Q3, Q4, Q5, Q7, Q8, SQ5, SQ7, SQ8, RS Q8, e-tron',
  Volkswagen: 'T-Roc, Taigo, T-Cross, Tiguan, Touareg, Atlas, ID.4, ID.5, Amarok',
  Porsche: 'Cayenne, Macan',
  Skoda: 'Kamiq, Yeti, Karoq, Kodiaq, Enyaq',
  Seat: 'Arona, Ateca, Tarraco',
  Cupra: 'Formentor, Ateca, Tavascan',
  Opel: 'Crossland, Mokka, Grandland, Antara, Frontera',
  Ford: 'Puma, EcoSport, Kuga, Edge, Explorer, Ranger, Mustang Mach-E, F-150, Bronco',
  Renault: 'Captur, Arkana, Austral, Koleos',
  Dacia: 'Duster, Bigster',
  Peugeot: '2008, 3008, 5008',
  Citroen: 'C5 Aircross',
  Fiat: '500X',
  'Alfa Romeo': 'Stelvio, Tonale',
  Toyota: 'C-HR, RAV4, Land Cruiser, Highlander, Hilux, bZ4X',
  Lexus: 'UX, NX, RX, LX, GX, RZ',
  Honda: 'HR-V, CR-V, ZR-V',
  Mazda: 'CX-3, CX-30, CX-5, CX-60, CX-7, CX-9',
  Nissan: 'Juke, Qashqai, X-Trail, Murano, Navara, Pathfinder, Patrol',
  Mitsubishi: 'ASX, Eclipse Cross, Outlander, Pajero, L200',
  Subaru: 'XV, Forester, Outback',
  Suzuki: 'Jimny, SX4, Vitara, S-Cross',
  Hyundai: 'Kona, Tucson, Santa Fe, Ioniq 5, ix35',
  Kia: 'Stonic, Niro, EV6, Sportage, Sorento, EV9',
  Volvo: 'XC40, EX30, XC60, XC70, XC90, EX90',
  'Land Rover': '*',
  Jaguar: 'E-Pace, F-Pace, I-Pace',
  Mini: 'Countryman',
  Tesla: 'Model X, Model Y, Cybertruck',
  Jeep: '*',
  Dodge: 'Durango, Ram',
  Chevrolet: 'Captiva, Tahoe, Silverado',
  Cadillac: 'Escalade, XT5',
  Infiniti: 'QX50, QX70, QX80',
  Maserati: 'Levante, Grecale',
  Bentley: 'Bentayga',
  'Rolls-Royce': 'Cullinan',
  Ferrari: 'Purosangue',
  Lamborghini: 'Urus',
  'Aston Martin': 'DBX',
  Smart: '#1',
  MG: 'ZS, HS, Marvel R',
  BYD: 'Atto 3, Tang, Seal U',
};
const isSuv = (make, model) => !!SUV[make] && (SUV[make] === '*' || SUV[make].split(', ').includes(model));

// Chassis codes say the model and roughly the year: older paint, lower estimate.
const CODES = {
  // Mercedes-Benz
  w124: ['Mercedes-Benz', 'E-Class', 1990], w140: ['Mercedes-Benz', 'S-Class', 1995], w163: ['Mercedes-Benz', 'ML', 2001], w164: ['Mercedes-Benz', 'ML', 2008],
  w166: ['Mercedes-Benz', 'ML', 2013], w202: ['Mercedes-Benz', 'C-Class', 1997], w203: ['Mercedes-Benz', 'C-Class', 2003], w204: ['Mercedes-Benz', 'C-Class', 2010],
  w205: ['Mercedes-Benz', 'C-Class', 2017], w206: ['Mercedes-Benz', 'C-Class', 2022], w210: ['Mercedes-Benz', 'E-Class', 1999], w211: ['Mercedes-Benz', 'E-Class', 2006],
  w212: ['Mercedes-Benz', 'E-Class', 2012], w213: ['Mercedes-Benz', 'E-Class', 2019], w214: ['Mercedes-Benz', 'E-Class', 2024], w220: ['Mercedes-Benz', 'S-Class', 2002],
  w221: ['Mercedes-Benz', 'S-Class', 2009], w222: ['Mercedes-Benz', 'S-Class', 2017], w223: ['Mercedes-Benz', 'S-Class', 2022], w463: ['Mercedes-Benz', 'G-Class', 2012],
  w464: ['Mercedes-Benz', 'G-Class', 2024], x164: ['Mercedes-Benz', 'GL', 2009], x166: ['Mercedes-Benz', 'GL', 2014], w169: ['Mercedes-Benz', 'A-Class', 2007],
  w176: ['Mercedes-Benz', 'A-Class', 2015], w177: ['Mercedes-Benz', 'A-Class', 2020], w639: ['Mercedes-Benz', 'Vito', 2010], w447: ['Mercedes-Benz', 'V-Class', 2019],
  // BMW
  e30: ['BMW', '3 Series', 1988], e36: ['BMW', '3 Series', 1995], e46: ['BMW', '3 Series', 2002], e90: ['BMW', '3 Series', 2008], e91: ['BMW', '3 Series', 2008],
  e92: ['BMW', '4 Series', 2009], f30: ['BMW', '3 Series', 2015], f31: ['BMW', '3 Series', 2015], g20: ['BMW', '3 Series', 2021], g21: ['BMW', '3 Series', 2021],
  e34: ['BMW', '5 Series', 1992], e39: ['BMW', '5 Series', 1999], e60: ['BMW', '5 Series', 2006], e61: ['BMW', '5 Series', 2006], f10: ['BMW', '5 Series', 2013],
  f11: ['BMW', '5 Series', 2013], g30: ['BMW', '5 Series', 2020], g31: ['BMW', '5 Series', 2020], g60: ['BMW', '5 Series', 2024], e38: ['BMW', '7 Series', 1998],
  e65: ['BMW', '7 Series', 2005], f01: ['BMW', '7 Series', 2012], g11: ['BMW', '7 Series', 2018], e53: ['BMW', 'X5', 2003], e70: ['BMW', 'X5', 2010],
  f15: ['BMW', 'X5', 2016], g05: ['BMW', 'X5', 2021], e71: ['BMW', 'X6', 2011], f16: ['BMW', 'X6', 2017], g06: ['BMW', 'X6', 2022], e83: ['BMW', 'X3', 2006],
  f25: ['BMW', 'X3', 2013], g01: ['BMW', 'X3', 2020], e87: ['BMW', '1 Series', 2008], f20: ['BMW', '1 Series', 2015],
  // Audi platforms
  b5: ['Audi', 'A4', 1998], b6: ['Audi', 'A4', 2003], b7: ['Audi', 'A4', 2006], b8: ['Audi', 'A4', 2011], b9: ['Audi', 'A4', 2018],
  c5: ['Audi', 'A6', 2000], c6: ['Audi', 'A6', 2007], c7: ['Audi', 'A6', 2014], c8: ['Audi', 'A6', 2021],
  // Volkswagen Golf generations
  mk4: ['Volkswagen', 'Golf', 2001], mk5: ['Volkswagen', 'Golf', 2006], mk6: ['Volkswagen', 'Golf', 2010], mk7: ['Volkswagen', 'Golf', 2015], mk8: ['Volkswagen', 'Golf', 2021],
};

// Performance and luxury badges move a car up a tier.
const SPORT = [/\bamg\b/, /\bbrabus\b/, /\bm ?(2|3|4|5|6|8)\b/, /\bx ?[3-7] ?m\b/, /\bm ?competition\b/, /\bcompetition\b/, /\brs ?\d\b/, /\brs\b/, /\bs ?[3-8]\b/, /\bsq ?[5-8]\b/, /\bgti\b/, /\bgolf r\b/, /\btype r\b/, /\bst\b/, /\bsvr\b/, /\bsrt\b/, /\btrackhawk\b/, /\bhellcat\b/, /\bnismo\b/, /\bgt ?3\b/, /\bturbo s\b/, /\bmansory\b/, /\bcupra\b/, /\bn performance\b/, /\bgr\b/];
const LUXURY = [/\bmaybach\b/, /\bs class\b/, /\bs ?(500|580|600|63|65)\b/, /\bg ?(63|65)\b/, /\bg class\b/, /\bgls ?(600|63)\b/, /\b7 series\b/, /\b8 series\b/, /\bm8\b/, /\ba8\b/, /\bs8\b/, /\brange rover\b/, /\bescalade\b/, /\bls\b/, /\blx\b/, /\bpanamera\b/, /\b911\b/, /\bi7\b/, /\bxm\b/, /\beqs\b/];

const TIER_RANK = { std: 0, premium: 1, sport: 2, luxury: 3 };
export const TIER_LABEL = { std: 'стандартен клас', premium: 'премиум марка', sport: 'спортна версия', luxury: 'луксозен клас' };

// Cyrillic is spelled out in Latin on both sides, so "бмв х5" meets "bmw x5"
const CYR = { а: 'a', б: 'b', в: 'v', г: 'g', д: 'd', е: 'e', ж: 'zh', з: 'z', и: 'i', й: 'y', к: 'k', л: 'l', м: 'm', н: 'n', о: 'o', п: 'p', р: 'r', с: 's', т: 't', у: 'u', ф: 'f', х: 'x', ц: 'ts', ч: 'ch', ш: 'sh', щ: 'sht', ъ: 'a', ь: '', ю: 'yu', я: 'ya' };
function norm(s) {
  return ` ${s.toLowerCase()
    .replace(/[а-я]/g, (c) => CYR[c] ?? c)
    .replace(/ë/g, 'e').replace(/š/g, 's')
    .replace(/[-_/.,+()]/g, ' ')
    .replace(/([a-z])(\d)/g, '$1 $2').replace(/(\d)([a-z])/g, '$1 $2')
    .replace(/\s+/g, ' ').trim()} `;
}
// alias "x6" → " x 6 ", so "BMW X6", "bmw x 6" and "X6M" all meet it; '~' aliases are regexes
const has = (text, alias) => (alias.startsWith('~')
  ? new RegExp(`(^| )(${alias.slice(1)})( |$)`).test(text)
  : text.includes(norm(alias)));

// split on '|' only outside brackets, so regex alternations stay whole
function splitTop(str) {
  const out = []; let depth = 0, cur = '';
  for (const ch of str) {
    if (ch === '(') depth++;
    if (ch === ')') depth--;
    if (ch === '|' && depth === 0) { out.push(cur); cur = ''; } else cur += ch;
  }
  out.push(cur);
  return out;
}

const MODELS = [];
DB.forEach(([make, aliases, tier, groups]) => {
  Object.entries(groups).forEach(([size, list]) => {
    list.split(/,\s*/).forEach((entry) => {
      const [name, al] = entry.split(':');
      MODELS.push({ make, makeAliases: aliases, tier, size, name, aliases: splitTop(al) });
    });
  });
});

/** Suggestions for the car field, e.g. "BMW X6". */
export const SUGGESTIONS = MODELS.map((m) => `${m.make} ${m.name}`);

export function recognize(input) {
  const raw = (input || '').trim();
  if (raw.length < 2) return null;
  const t = norm(raw);
  // "c200" and "c 200" both reach the regex aliases
  const tight = ` ${raw.toLowerCase().replace(/[-_/.,+()]/g, ' ').replace(/\s+/g, ' ').trim()} `;
  const match = (alias) => has(t, alias) || (alias.startsWith('~') && has(tight, alias));

  const code = Object.keys(CODES).find((c) => new RegExp(`(^| )${c}( |$)`).test(tight) || t.includes(norm(c)));
  let year = (raw.match(/\b(19[5-9]\d|20[0-4]\d)\b/) || [])[1];
  year = year ? +year : null;

  const makeOf = MODELS.find((m) => m.makeAliases.some((a) => t.includes(norm(a))));
  let make = makeOf ? makeOf.make : null;
  const pool = make ? MODELS.filter((m) => m.make === make) : MODELS;
  // the most specific alias wins: "range rover sport" over "range rover"
  let best = null, bestLen = 0;
  pool.forEach((m) => m.aliases.forEach((a) => {
    if (!match(a)) return;
    const len = a.startsWith('~') ? 3 : a.length;
    if (len > bestLen) { best = m; bestLen = len; }
  }));
  // a bare number or two letters ("3", "gl") only counts when the make is known
  if (best && !make && bestLen <= 2) best = null;
  // a chassis code counts only if it fits the make or model already read ("Passat B6" is not an Audi)
  const codeFits = code && (!make || make === CODES[code][0]) && (!best || best.make === CODES[code][0]);
  if (codeFits) {
    if (!best) best = MODELS.find((m) => m.make === CODES[code][0] && m.name === CODES[code][1]) || null;
    if (!make) make = CODES[code][0];
    if (!year) year = CODES[code][2];
  }
  // Golf 4, Golf 5 … and Passat B5–B8 name a generation
  const gen = t.match(/ golf (\d) /);
  if (!year && best && best.name === 'Golf' && gen) year = { 3: 1995, 4: 2001, 5: 2006, 6: 2010, 7: 2015, 8: 2021 }[gen[1]] || null;
  const pg = t.match(/ b (\d) /);
  if (!year && best && best.name === 'Passat' && pg) year = { 5: 1999, 6: 2007, 7: 2012, 8: 2017 }[pg[1]] || null;
  // "Peugeot 2008" is a model, not a year
  if (best && year && best.name === String(year) && (raw.match(/\b(19[5-9]\d|20[0-4]\d)\b/g) || []).length < 2) year = null;
  // "джип", "SUV": a big car even when the model is not in the list
  const bigWord = /(^| )(jeep|dzhip|dzhipka|suv|offroad)( |$)/.test(t);
  if (!best && !make) return { known: false, year, size: bigWord ? 'large' : null, suv: bigWord };

  const base = best || { make, tier: makeOf ? makeOf.tier : 'std', size: bigWord ? 'large' : null, name: '' };
  let tier = base.tier;
  if (SPORT.some((r) => r.test(t)) && TIER_RANK.sport > TIER_RANK[tier]) tier = 'sport';
  if (LUXURY.some((r) => r.test(t) || r.test(` ${base.name.toLowerCase().replace(/-/g, ' ')} `)) && TIER_RANK.luxury > TIER_RANK[tier]) tier = 'luxury';
  return {
    known: true, make: base.make, model: base.name, size: base.size, tier, year,
    // "Mercedes-Maybach GLS 600" reads as the Maybach model, but it is an SUV
    suv: isSuv(base.make, base.name) || (!base.name && bigWord) || (base.name === 'Maybach' && / gls /.test(t)),
    label: [base.make, base.name].filter(Boolean).join(' '),
  };
}
