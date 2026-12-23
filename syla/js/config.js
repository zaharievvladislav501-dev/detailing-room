// Всичко, което собственикът може да сменя без да пипа останалия код.
export const SHOP = {
  // Адрес, на който се изпраща поръчката (POST, JSON). Докато е празен, касата работи в тестов режим.
  orderEndpoint: '',
  sizes: ['S', 'M', 'L', 'XL'],
  bundleDiscount: 5,           // € отстъпка за всеки пълен комплект
  contact: { phone: '', email: '', instagram: '' }, // попълненото се показва в „Помощ“
  holiday: true,               // коледна елха, венци и лампички
};

export const PRODUCTS = {
  tee:    { name: 'Червена тениска', price: 39, front: 'tee_f', back: 'tee_b', set: 'red',
            text: 'Отпред 24 и SYLA по долния ръб. На гърба шест ръце и номер 001 / 024.' },
  sweat:  { name: 'Черно долнище', price: 48, front: 'sweat_f', back: 'sweat_b', set: 'red',
            text: 'Дебели светли връзки с метални кинжали, SYLA на бедрото, 24 на задния джоб.' },
  jacket: { name: 'Горнище с червен надпис', price: 65, front: 'jacket_f', back: 'jacket_b', set: 'black',
            text: 'Висока яка с цип, SYLA по дължината, 24 на гърдите и подпис на гърба.' },
  track:  { name: 'Долнище с червен надпис', price: 65, front: 'track_f', back: 'track_b', set: 'black',
            text: 'SYLA по целия крачол, подпис на бедрото, 24 на задния джоб.' },
};

export const SETS = {
  red:   { name: 'Червена тениска с черно долнище', items: ['tee', 'sweat'], look: 'look1' },
  black: { name: 'Черен екип', items: ['jacket', 'track'], look: 'look2' },
};

export const setFull = id => SETS[id].items.reduce((s, p) => s + PRODUCTS[p].price, 0);
export const setPrice = id => setFull(id) - SHOP.bundleDiscount;
