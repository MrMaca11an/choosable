"""Curated file overrides after inspecting source filenames and descriptions."""
import json, concurrent.futures as cf
from import_media import ROOT,OUT,metadata,process
OVERRIDES={
'avocado-salad':'Argentine avocado salad with tomato and red bell pepper in a glass bowl.jpg',
'fried-rice':'Fried Vegetable Rice.jpeg',
'taco':'Vegetables and Black Bean Tacos (7212559656).jpg',
'salmon':'Liat Portal for Foodie Disorder - Oven-baked teriyaki salmon with vegetables.jpg',
'curry':'Chicken Curry & Rice (3).jpg',
'risotto':'-2019-12-22 Mushroom Risotto with onion and herbs finished with Parmesan and Mushroom, Trimingham.JPG',
'fish-taco':'Fish taco-1.jpg',
'quinoa':'Quinoa con verduras - Quinoa with vegetables (4977323782).jpg',
'buckwheat':'Гречана каша2.jpg',
'оливковое масло':'2023 Oliwa z oliwek Garda DOP (1).jpg',
'яйца':'2014.04.24 Chiken Eggs in Belarus Minsk Zeleny Lug.jpg',
'сливочное масло':'A mound of butter.jpg',
'булочка':'CrunchyBuns.JPG',
'говядина':'2018-04-22 Minced beef meat.jpg',
'курица':'Chicken breasts-01.jpg',
'рис':'Thai jasmine rice uncooked.jpg',
'фасоль':'Kidney beans (already cooked).jpg',
'лайм':'2limes.tif',
'лосось':'Raw salmon fillets.jpg',
'брокколи':'Liat Portal for Foodie Disorder - Broccoli from San Francisco farmers market.jpg',
'тесто для пиццы':'生地玉.JPG',
'базилик':'Basil leaves.jpg',
'мука':'All-Purpose Flour (4107895947).jpg',
'нут':'Chickpeas - The Coconut Island 2025-10-05.jpg',
'водоросли':'Dried wakame.jpg',
'треска':'Cod fillet.jpg',
'капуста':'Cabbage in a stack.jpg',
'сметана':'Sour Cream.jpg',
'киноа':'QuinoaGrains.jpg',
'гречка':'Kasha.png',
'салат':'Fresh Green Lettuce Leaves on a Plate.jpg',
}
def main():
 a=json.loads((ROOT/'catalog.json').read_text());b=json.loads((ROOT/'ingredients.json').read_text())
 info=metadata(list(OVERRIDES.values()))
 def task(row):
  photo=OVERRIDES[row['id']];m=process(row,photo,info.get(photo.replace(' ','_')))
  return row,m
 with cf.ThreadPoolExecutor(max_workers=5) as pool:
  for row,m in pool.map(task,[r for r in a+b if r['id'] in OVERRIDES]):
   if m:row['media']=m
   else:row.pop('media',None)
   print(row['id'],m['file'] if m else 'MISSING',flush=True)
 for name,data in [('catalog.json',a),('ingredients.json',b)]:
  (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 used={r['media']['path'].split('/')[-1] for r in a+b if 'media' in r}
 for p in OUT.glob('*.webp'):
  if p.name not in used:p.unlink()
 print('Dishes:',sum('media' in r for r in a),'Ingredients:',sum('media' in r for r in b))
if __name__=='__main__':main()
