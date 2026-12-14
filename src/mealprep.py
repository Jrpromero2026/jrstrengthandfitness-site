"""/meal-prep-calculator: a free, public calculator. Nothing is saved and nothing is sent anywhere.

Weigh a food raw and cooked, say how many portions, and the page shows what one portion weighs.
Add the food's nutrition per 100 g (and whether those numbers are for raw or cooked food) to see
calories and macros per portion.

The arithmetic is NOT written here. public/assets/meal-prep-engine.js is built from the same
@traincnd/nutrition package the JR Strength app runs (in the built-for-her repository:
`node scripts/build-meal-prep-web.mjs <this repo>/public/assets/meal-prep-engine.js`). Rebuild and
commit that file if the engine changes. This module is only the page and the form wiring.

Rules the page keeps (same as the app):
- Raw numbers are only ever applied to the raw weight, cooked numbers to the cooked weight.
- A value that was not entered is "not known". It is never shown as 0.
"""
import hashlib
import os

from ui import hero, sec

_ENGINE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "assets", "meal-prep-engine.js")
# The file's own hash, so browsers fetch the new engine after a rebuild.
ENGINE_VER = hashlib.sha1(open(_ENGINE, "rb").read()).hexdigest()[:10]

APP_URL = "https://app.jrstrengthandfitness.com"
PATH = "/meal-prep-calculator"

_FOOD = """<template id="mp-food">
<fieldset class="mp-food">
<legend class="sr">Food</legend>
<div class="field"><label>Food <span class="hint">optional</span></label><input type="text" data-k="name" maxlength="80" autocomplete="off" placeholder="Chicken thighs"></div>
<div class="mp-row">
<div class="field"><label>Raw weight</label><input type="text" inputmode="decimal" data-k="raw" autocomplete="off"></div>
<div class="field"><label>Cooked weight</label><input type="text" inputmode="decimal" data-k="cooked" autocomplete="off"></div>
<div class="field"><label>Unit</label><select data-k="unit"><option value="g">g</option><option value="oz">oz</option><option value="lb">lb</option><option value="kg">kg</option></select></div>
<div class="field"><label>Portions</label><input type="text" inputmode="numeric" data-k="portions" autocomplete="off" placeholder="6"></div>
</div>
<label class="choice" data-raw-row hidden><input type="checkbox" data-k="servedRaw"> <span>I eat this raw (fruit, salad)</span></label>
<details class="mp-nut">
<summary>Add calories and macros</summary>
<div class="stack" style="gap:16px;padding-top:16px">
<fieldset class="field"><legend>These numbers are for the food when it is</legend>
<div class="choices"><label class="choice"><input type="radio" data-k="state" value="raw"> <span>Raw</span></label><label class="choice"><input type="radio" data-k="state" value="cooked"> <span>Cooked</span></label></div>
<span class="hint">Check the label or the database entry. Raw numbers go with the raw weight. Cooked numbers go with the cooked weight.</span></fieldset>
<p class="form-note" style="margin:0">Type what 100 g of the food holds.</p>
<div class="mp-row">
<div class="field"><label>Calories</label><input type="text" inputmode="decimal" data-k="kcal" autocomplete="off"></div>
<div class="field"><label>Protein (g)</label><input type="text" inputmode="decimal" data-k="protein" autocomplete="off"></div>
<div class="field"><label>Carbs (g)</label><input type="text" inputmode="decimal" data-k="carbs" autocomplete="off"></div>
<div class="field"><label>Fat (g)</label><input type="text" inputmode="decimal" data-k="fat" autocomplete="off"></div>
</div>
</div>
</details>
<div class="mp-out" data-out aria-live="polite"></div>
<button type="button" class="mp-remove" data-remove>Remove this food</button>
</fieldset>
</template>"""

BODY = (
    hero("Free tool", "Meal prep<br>calculator",
         "Weigh what you cooked and say how many portions you want. You get the weight of one portion. "
         "Add the food’s nutrition to see calories and macros too. Nothing is saved.",
         short=True, size="h-display")
    + sec("light", f"""<form class="form-card" id="mp-form" novalidate onsubmit="return false">
<noscript><p class="form-status">This calculator needs JavaScript turned on.</p></noscript>
<div id="mp-foods" class="stack" style="gap:28px"></div>
<div class="btns"><button type="button" class="btn btn-line" id="mp-add">Add another food</button></div>
<p class="form-note">Want to keep your prep and log a portion in one tap? <a href="{APP_URL}" rel="noopener" data-track="Meal prep: open the app">Save it in the JR Strength app</a>.</p>
</form>
{_FOOD}""", label="Meal prep calculator")
    + sec("gray", """<div class="split top">
<div class="main stack prose" style="gap:18px">
<span class="eyebrow">How it works</span>
<h2 class="h-md">Cooking changes the weight, not the food.</h2>
<p>Meat loses water in the pan, so it weighs less after cooking. Rice and pasta soak water up, so they weigh more. The calories you started with are still there, spread through a different weight.</p>
<p>That is why one number matters: is the nutrition on your label for the food raw or cooked? Raw numbers belong with the raw weight. Cooked numbers belong with the cooked weight. Mix them up and the count can be off by a third or more.</p>
<p>This calculator keeps them matched. If you enter raw numbers, it uses your raw weight for the total, then divides by your portions. If something is missing, it tells you what it needs. It never fills a gap with zero.</p>
<p>Cooking with oil or sauce? Those calories are extra, and this page does not add them. The app handles full recipes.</p>
</div>
</div>""", mark=False)
)

SCRIPT = """<script defer src="/assets/meal-prep-engine.js?v=ENGINE_VER"></script>
<script>
document.addEventListener('DOMContentLoaded',function(){
  var E=window.MealPrepEngine, list=document.getElementById('mp-foods'), tpl=document.getElementById('mp-food');
  if(!E||!list||!tpl) return;
  var seq=0;
  function num(s){ s=String(s||'').trim().replace(',','.'); if(s==='') return null; var n=Number(s); return isFinite(n)&&n>=0?n:null; }
  function grams(s,unit){ var n=num(s); return n===null?null:E.toGrams(n,unit); }
  function show(g,unit){ return E.roundTo(E.fromGrams(g,unit),2)+' '+unit; }
  function esc(s){ return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];}); }
  function line(cls,html){ return '<p class="'+cls+'">'+html+'</p>'; }

  function calc(card){
    var v={}; card.querySelectorAll('[data-k]').forEach(function(el){
      if(el.type==='radio'){ if(el.checked) v[el.dataset.k]=el.value; }
      else if(el.type==='checkbox') v[el.dataset.k]=el.checked;
      else v[el.dataset.k]=el.value;
    });
    var unit=v.unit||'g', raw=grams(v.raw,unit), cooked=grams(v.cooked,unit);
    var rawOnly=raw!==null&&cooked===null;
    card.querySelector('[data-raw-row]').hidden=!rawOnly;
    var count=num(v.portions); count=count!==null&&count>=1&&count<=99&&Math.floor(count)===count?count:null;
    var per={kcal:num(v.kcal),protein:num(v.protein),carbs:num(v.carbs),fat:num(v.fat)};
    var typed=per.kcal!==null||per.protein!==null||per.carbs!==null||per.fat!==null;
    var profile=v.state&&typed?{basisState:v.state,basis:'label',per100g:per}:null;
    var batch=E.computeSingleBatch({name:v.name||'Food',rawWeightG:raw,cookedWeightG:cooked,servedState:rawOnly&&v.servedRaw?'raw':null,profile:profile});
    var out=card.querySelector('[data-out]'), p=batch.pending, html='';
    function has(r){ return p.indexOf(r)>-1; }
    if(has('needs_weight')){ out.innerHTML=line('mp-note','Add a weight to see portions.'); return; }
    if(has('confirm_served_raw')){ out.innerHTML=line('mp-note','Add the cooked weight. If you eat this raw, tick the box above.'); return; }
    if(batch.finishedWeightG===null){ out.innerHTML=line('mp-note','Add the cooked weight to see portions.'); return; }
    if(count===null){ out.innerHTML=line('mp-note','Add how many portions, from 1 to 99.'); return; }
    var plan=E.planPortions(batch,{mode:'equal',count:count}), one=plan.portions[0];
    if(!one){ out.innerHTML=line('mp-note','Check the numbers above.'); return; }
    html+=line('mp-big','<strong>'+show(one.weightG,'g')+'</strong> per portion'+(unit!=='g'?' ('+show(one.weightG,unit)+')':''));
    var facts=[];
    if(one.rawEquivalentG!==null&&batch.cookedWeightG!==null) facts.push(show(one.rawEquivalentG,'g')+' raw in each');
    if(batch.yieldRatio!==null) facts.push('cooked weight is '+E.roundTo(batch.yieldRatio*100,1)+'% of raw');
    if(facts.length) html+=line('mp-sub',facts.join(' · '));
    var n=one.nutrition, parts=[];
    if(n.kcal!==null) parts.push('<strong>'+Math.round(n.kcal)+' kcal</strong>');
    if(n.protein!==null) parts.push(E.roundTo(n.protein,1)+' g protein');
    if(n.carbs!==null) parts.push(E.roundTo(n.carbs,1)+' g carbs');
    if(n.fat!==null) parts.push(E.roundTo(n.fat,1)+' g fat');
    if(parts.length) html+=line('mp-mac',parts.join(' · ')+' <span>per portion</span>');
    if(!typed) html+=line('mp-note','Calories and macros: add the food’s nutrition above to see them.');
    else if(!v.state) html+=line('mp-note','Pick raw or cooked so the numbers go with the right weight.');
    else if(has('needs_raw_weight')) html+=line('mp-note','These numbers are for raw food. Add the raw weight, or use numbers for the cooked food.');
    else if(has('needs_cooked_weight')) html+=line('mp-note','These numbers are for cooked food. Add the cooked weight, or use numbers for the raw food.');
    else if(has('missing_macro')) html+=line('mp-note','Not known yet: '+esc(batch.missingMacros.join(', '))+'. A blank is left out, not counted as zero.');
    out.innerHTML=html;
  }

  function add(){
    var card=tpl.content.firstElementChild.cloneNode(true), id='mp'+(++seq);
    card.querySelectorAll('.field').forEach(function(f,i){ var l=f.querySelector('label'), c=f.querySelector('input,select'); if(l&&c){ c.id=id+'-'+i; l.htmlFor=c.id; } });
    card.querySelectorAll('input[type=radio]').forEach(function(r){ r.name=id+'-state'; });
    card.addEventListener('input',function(){ calc(card); });
    card.addEventListener('change',function(){ calc(card); });
    card.querySelector('[data-remove]').addEventListener('click',function(){ card.remove(); sync(); });
    list.appendChild(card); calc(card); sync();
    return card;
  }
  function sync(){ var cards=list.querySelectorAll('.mp-food'); cards.forEach(function(c){ c.querySelector('[data-remove]').hidden=cards.length<2; }); }
  document.getElementById('mp-add').addEventListener('click',function(){ var c=add(); var f=c.querySelector('input'); if(f) f.focus(); window.va&&window.va('event',{name:'Meal prep: add food'}); });
  add();
});
</script>""".replace("ENGINE_VER", ENGINE_VER)

PAGES = [
    dict(path=PATH, file=PATH.lstrip("/") + ".html", active="",
         title="Meal Prep Calculator: Portion Weight, Calories & Macros | JR Strength & Fitness",
         description="Free meal prep calculator from JR Romero, CSCS. Enter the raw and cooked weight and your number of portions to get the weight, calories and macros of one portion.",
         body=BODY, script=SCRIPT),
]
