// The places that the street can be. Each day has another one. A drawing is fetched only when its day comes.
const LOAD = {
  penn: () => import('./places/penn.js'),
  jackson: () => import('./places/jackson.js'),
  promenade: () => import('./places/promenade.js'),
  union: () => import('./places/union.js'),
  bronx: () => import('./places/bronx.js'),
  fidi: () => import('./places/fidi.js'),
  prospect: () => import('./places/prospect.js'),
  canal: () => import('./places/canal.js'),
  george: () => import('./places/george.js'),
  central: () => import('./places/central.js'),
  jay: () => import('./places/jay.js'),
};
/** How high each drawing reaches, in summer, for every 24 units from left to right. The words in the sky keep away from it. At the harbor
    it leaves room for the ferry. */
export const SKYLINES = {
  penn: [130, 130, 130, 131, 146, 146, 140, 146, 145, 145, 146, 140, 146, 146, 131, 130, 130, 130, 152, 154, 156, 157, 158, 158, 159, 159, 158, 157, 156, 155, 182, 182, 182, 182, 182, 99, 94, 86, 77, 93, 240, 327, 278, 135, 61, 56, 56, 56, 56, 56, 56, 56, 56, 56, 56, 56],
  jackson: [174, 174, 174, 174, 174, 174, 159, 159, 159, 193, 193, 193, 233, 236, 193, 174, 174, 174, 174, 174, 137, 137, 200, 200, 200, 200, 200, 200, 200, 209, 207, 171, 171, 171, 168, 168, 168, 168, 200, 201, 201, 189, 189, 174, 174, 174, 174, 200, 200, 200, 200, 200, 171, 171, 171, 171],
  promenade: [124, 122, 95, 63, 60, 58, 56, 56, 58, 59, 59, 58, 115, 98, 160, 160, 160, 172, 172, 142, 142, 191, 196, 174, 174, 192, 190, 271, 232, 167, 183, 183, 183, 146, 110, 128, 159, 175, 174, 139, 125, 115, 110, 108, 113, 121, 132, 146, 163, 193, 213, 212, 165, 150, 139, 138],
  union: [208, 239, 248, 244, 234, 238, 216, 195, 195, 195, 195, 228, 224, 192, 192, 118, 134, 136, 131, 119, 109, 109, 101, 96, 122, 118, 92, 98, 101, 121, 127, 127, 116, 92, 54, 54, 54, 54, 166, 166, 249, 297, 299, 267, 166, 192, 192, 192, 231, 232, 192, 191, 204, 204, 204, 191],
  bronx: [197, 235, 242, 235, 211, 211, 211, 197, 197, 197, 197, 191, 200, 202, 203, 203, 203, 201, 202, 191, 191, 54, 54, 54, 54, 54, 54, 69, 90, 102, 103, 97, 97, 124, 132, 131, 221, 223, 223, 211, 211, 211, 197, 197, 197, 197, 191, 191, 201, 211, 211, 211, 211, 238, 240, 191],
  fidi: [1, 152, 243, 178, 87, 87, 87, 102, 103, 108, 113, 251, 301, 273, 237, 124, 118, 112, 187, 187, 187, 187, 187, 139, 139, 139, 205, 266, 266, 266, 205, 139, 56, 56, 56, 56, 56, 56, 56, 56, 56, 56, 56, 158, 158, 158, 163, 164, 164, 164, 164, 164, 157, 169, 169, 144],
  prospect: [184, 184, 184, 194, 194, 194, 194, 194, 194, 194, 201, 238, 194, 54, 54, 54, 54, 54, 54, 54, 77, 94, 99, 94, 166, 193, 196, 208, 228, 224, 193, 166, 126, 128, 128, 128, 130, 130, 136, 135, 133, 164, 180, 188, 189, 187, 177, 151, 220, 239, 254, 260, 259, 257, 241, 190],
  canal: [237, 246, 239, 242, 246, 237, 237, 224, 188, 188, 193, 193, 193, 193, 193, 193, 193, 193, 193, 193, 190, 92, 91, 91, 60, 62, 56, 56, 56, 56, 56, 56, 56, 56, 56, 56, 192, 192, 192, 192, 192, 164, 196, 200, 180, 180, 180, 180, 180, 134, 168, 183, 197, 171, 136, 129],
  george: [212, 245, 215, 217, 227, 217, 206, 202, 188, 169, 169, 143, 159, 156, 166, 166, 130, 144, 150, 145, 135, 130, 123, 106, 182, 258, 257, 143, 143, 143, 143, 142, 112, 112, 112, 112, 112, 115, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112, 112],
  central: [227, 235, 240, 237, 232, 215, 206, 155, 142, 142, 149, 142, 155, 152, 166, 166, 166, 166, 162, 253, 266, 219, 162, 219, 266, 254, 219, 172, 180, 179, 177, 170, 145, 145, 145, 145, 134, 128, 121, 228, 220, 169, 228, 220, 192, 228, 215, 135, 133, 133, 208, 247, 217, 206, 247, 224],
  jay: [191, 191, 191, 191, 202, 202, 202, 202, 202, 191, 191, 191, 191, 207, 230, 193, 175, 175, 146, 56, 56, 56, 56, 56, 56, 56, 56, 56, 103, 125, 244, 285, 285, 138, 133, 131, 132, 134, 149, 149, 149, 165, 241, 233, 165, 149, 149, 149, 87, 159, 159, 159, 159, 159, 159, 159],
};
export const PLACES = Object.keys(LOAD);
/** The longest words of any place. The page keeps room for them, so that nothing moves when another place comes. */
export const LONGEST = {
  name: 'Brooklyn Promenade', where: 'Brooklyn Heights, above the East River',
  text: 'Trinity Church, Federal Hall with Washington on its steps, and the Stock Exchange. When it is warm, the tables on Stone Street stay full until late. Afterwards the street belongs to a cat.',
};

/** The place's number on the day that it is in New York. */
export function placeOn(now) {
  const [month, day, year] = now.toLocaleDateString('en-US', { timeZone: 'America/New_York', year: 'numeric', month: 'numeric', day: 'numeric' }).split('/').map(Number);
  return (Date.UTC(year, month - 1, day) / 86400000) % PLACES.length;
}

export async function load(id) {
  const { default: place } = await LOAD[id]();
  return { ...place, skyline: SKYLINES[id] };
}
