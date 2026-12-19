/*
  DETAILING ROOM: настройки на сайта.
  Променете стойностите тук; скриптът ги прилага навсякъде в страницата
  (елементите с атрибут data-site="...").

  ЗА ПОТВЪРЖДЕНИЕ ОТ КЛИЕНТА:
  - phonePrimary: 0894289998 — потвърден (декември 2026). Публичният запис
    +359 89 427 9998 е грешен и трябва да се поправи в Google/директориите.
  - postalCode: в директориите се срещат 1138 и 1715.
  - hours: работното време не е потвърдено, затова е null (не се показва).
  - formEndpoint: без адрес формулярът отваря имейл клиента на посетителя с
    попълнено писмо. С адрес (напр. Formspree, Getform, собствен бекенд)
    изпраща JSON с POST.
*/
export const SITE = {
  name: 'DETAILING ROOM',
  phonePrimary: { display: '089 428 9998', tel: '+359894289998' },
  phoneSecondary: { display: '089 699 6692', tel: '+359896996692' },
  email: 'detailingroom696@gmail.com',
  address: {
    street: 'ул. „Виднището“ 1',
    district: 'кв. Горубляне',
    city: 'София',
    postalCode: '', // 1138 или 1715: чака потвърждение
  },
  mapsQuery: 'Detailing Room, ул. Виднището 1, Горубляне, София',
  facebook: 'https://www.facebook.com/profile.php?id=100067511852153',
  hours: null,
  formEndpoint: '',
  // 3D модел за началния екран. Сменете с .glb файл на BMW X6, когато е наличен.
  // Моделът трябва да е ориентиран с предницата към +Z и колелата на земята.
  carModel: 'assets/models/car.glb',
};
