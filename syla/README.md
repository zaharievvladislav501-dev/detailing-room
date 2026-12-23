# SYLA 24

Самостоятелен статичен сайт. Стартира се с който и да е статичен сървър от тази папка.

- `js/config.js`: цени, текстове, размери, отстъпка за комплект, коледна украса (`holiday`) и `orderEndpoint`.
- `orderEndpoint` е празен, затова касата е в тестов режим. Щом се попълни адрес, поръчката се праща там като JSON (POST).
- `js/main.js` води камерата и екраните, `js/store.js` сглобява магазина, `js/city.js` е градът, `js/cart.js` е касата.
- `?intro` пуска началото отново, `#tshirts`, `#pants`, `#tracksuits`, `#probna`, `#kasa` отварят направо съответното място.

`tools/` пази скриптовете, с които са направени 3D моделът и светлината (Python, Blender `bpy`). Ред: `seg.py`, `prep.py`, `textures.py`, `build.py export`, `build.py bake <shell|fix|street> 72`, `dn.py`, `post.py`. Пътищата в тях са за работна папка с подпапки `src`, `cut`, `tex`, `mesh`, `m`, а `store.glb` се компресира с `gltf-transform meshopt`.
