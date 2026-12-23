# SYLA 24

Самостоятелен статичен сайт. Стартира се с който и да е статичен сървър от тази папка.

- `js/config.js`: цени, текстове, размери, отстъпка за комплект, коледна украса (`holiday`) и `orderEndpoint`.
- `orderEndpoint` е празен, затова касата е в тестов режим. Щом се попълни адрес, поръчката се праща там като JSON (POST).
- `js/main.js` води камерата и екраните, `js/store.js` сглобява магазина, `js/city.js` е градът, `js/post.js` е размазването и сиянието, `js/sound.js` са звуците, `js/cart.js` е касата.
- `contact` в `js/config.js`: телефон, имейл и Instagram. Попълненото се показва в „Помощ“.
- `?intro` пуска началото отново, `#tshirts`, `#pants`, `#tracksuits`, `#probna`, `#kasa` отварят направо съответното място.

`tools/` пази скриптовете, с които са направени 3D моделът и светлината (Python, Blender `bpy`). Ред: `seg.py`, `prep.py`, `textures.py`, `build.py export`, `build.py bake <shell|fix|street> 72`, `dn.py`, `post.py`. Пътищата в тях са за работна папка с подпапки `src`, `cut`, `tex`, `mesh`, `m`, а `store.glb` се компресира с `gltf-transform meshopt`.

## Градът

Сградите, колите и лампата са от Sketchfab с лиценз CC BY 4.0. Авторите са изброени в „Помощ“ на сайта и този списък трябва да остане там. Моделите са преработени: `tools/city.py` изпича нощната светлина по сградите, `cars.py` прави колите, `cexp.py` събира `models/city.glb`. `graf.py` рисува графитите, `lay.py` намачкваните дрехи, `people.py` релефа на хората, `extra.py` ги пакетира в `models/extra.bin`.

Сайтът не чете `.glb` и `.bin` направо, а текстовите им копия `models/*_glb.json` и `models/extra_bin.json`. След всяка промяна на модел пусни `python3 tools/pack.py`.
