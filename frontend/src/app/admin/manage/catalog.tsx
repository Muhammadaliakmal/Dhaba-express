"use client";

import { useCallback, useState, type FormEvent } from "react";
import { api, type Category, type Customization, type Food, type Ingredient, type Recipe } from "@/lib/api";
import { money } from "@/lib/shop";
import { boxClass, buttonClass, Feedback, Field, formValues, inputClass, usePanel } from "./panel";

async function loadMenu() {
  const [categories, foods] = await Promise.all([api.adminCategories(), api.adminFoods()]);
  return { categories, foods };
}

export function MenuPanel() {
  const panel = usePanel(loadMenu);
  const { data, busy, run } = panel;

  function saveCategory(event: FormEvent<HTMLFormElement>, id?: string) {
    const form = event.currentTarget;
    const values = formValues(event);
    void run(() => api.saveCategory({
      name: String(values.get("name")).trim(),
      description: String(values.get("description")).trim() || null,
      is_active: values.has("active"),
    }, id)).then((ok) => { if (ok && !id) form.reset(); });
  }

  function saveFood(event: FormEvent<HTMLFormElement>, id?: string) {
    const form = event.currentTarget;
    const values = formValues(event);
    void run(() => api.saveFood({
      name: String(values.get("name")).trim(),
      description: String(values.get("description")).trim() || null,
      category_id: String(values.get("category")),
      price: Math.round(Number(values.get("price")) * 100),
      cook_seconds: Number(values.get("seconds")),
      is_available: values.has("available"),
    }, id)).then((ok) => { if (ok && !id) form.reset(); });
  }

  function saveOption(event: FormEvent<HTMLFormElement>, foodId: string, optionId?: string) {
    const form = event.currentTarget;
    const values = formValues(event);
    void run(() => api.saveOption(foodId, {
      name: String(values.get("name")).trim(), price_delta: Math.round(Number(values.get("price")) * 100),
      is_required: values.has("required"), is_active: values.has("active"),
    }, optionId)).then((ok) => { if (ok && !optionId) form.reset(); });
  }

  return <div className="space-y-5">
    <Feedback {...panel} loading={!data} />
    {data && <>
      <section className={boxClass}>
        <h2 className="mb-3 text-lg font-semibold">Categories</h2>
        <form className="grid items-end gap-2 sm:grid-cols-4" onSubmit={saveCategory}>
          <CategoryFields />
          <button disabled={busy} className={buttonClass}>Add category</button>
        </form>
        {!data.categories.length && <p className="mt-2 text-sm text-zinc-600">No categories yet.</p>}
        {data.categories.map((category) => <details key={category.id} className="mt-3 border-t pt-2">
          <summary className="cursor-pointer">{category.name}{!category.is_active && " (inactive)"}</summary>
          <form key={JSON.stringify(category)} className="mt-2 grid items-end gap-2 sm:grid-cols-4"
            onSubmit={(event) => saveCategory(event, category.id)}>
            <CategoryFields category={category} />
            <button disabled={busy} className={buttonClass}>Save category</button>
          </form>
        </details>)}
      </section>
      <section className={boxClass}>
        <h2 className="mb-3 text-lg font-semibold">Dishes</h2>
        {data.categories.length > 0 ? <form className="grid items-end gap-2 sm:grid-cols-3" onSubmit={saveFood}>
          <FoodFields categories={data.categories} />
          <button disabled={busy} className={buttonClass}>Add dish</button>
        </form> : <p className="text-sm text-zinc-600">Add a category before creating a dish.</p>}
        {!data.foods.length && <p className="mt-2 text-sm text-zinc-600">No dishes yet.</p>}
        {data.foods.map((food) => <details key={food.id} className="mt-3 border-t pt-2">
          <summary className="cursor-pointer">{food.name} · {money(food.price)}{food.is_soft_deleted ? " (archived)" : !food.is_available ? " (unavailable)" : ""}</summary>
          {!food.is_soft_deleted && <div className="mt-3 space-y-3">
            <form key={JSON.stringify(food)} className="grid items-end gap-2 sm:grid-cols-3" onSubmit={(event) => saveFood(event, food.id)}>
              <FoodFields food={food} categories={data.categories} />
              <button disabled={busy} className={buttonClass}>Save dish</button>
            </form>
            <button type="button" disabled={busy} className="text-sm text-red-700" onClick={() => {
              if (window.confirm(`Archive ${food.name}?`)) void run(() => api.deactivateFood(food.id), "Dish archived.");
            }}>Archive dish</button>
            <h3 className="font-medium">Customizations</h3>
            {food.customizations.map((option) => <form key={JSON.stringify(option)} className="grid items-end gap-2 sm:grid-cols-5"
              onSubmit={(event) => saveOption(event, food.id, option.id)}>
              <OptionFields option={option} />
              <button disabled={busy} className={buttonClass}>Save option</button>
            </form>)}
            <form className="grid items-end gap-2 sm:grid-cols-5" onSubmit={(event) => saveOption(event, food.id)}>
              <OptionFields />
              <button disabled={busy} className={buttonClass}>Add option</button>
            </form>
          </div>}
        </details>)}
      </section>
    </>}
  </div>;
}

function CategoryFields({ category }: { category?: Category }) {
  return <>
    <Field label="Name"><input className={inputClass} name="name" required maxLength={50} defaultValue={category?.name} /></Field>
    <Field label="Description"><input className={inputClass} name="description" maxLength={500} defaultValue={category?.description ?? ""} /></Field>
    <label className="text-sm"><input className="mr-2" name="active" type="checkbox" defaultChecked={category?.is_active ?? true} />Active</label>
  </>;
}

function FoodFields({ categories, food }: { categories: Category[]; food?: Food }) {
  return <>
    <Field label="Dish name"><input className={inputClass} name="name" required maxLength={100} defaultValue={food?.name} /></Field>
    <Field label="Category"><select className={inputClass} name="category" defaultValue={food?.category_id}>
      {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
    </select></Field>
    <Field label="Description"><input className={inputClass} name="description" maxLength={500} defaultValue={food?.description ?? ""} /></Field>
    <Field label="Price (PKR)"><input className={inputClass} name="price" type="number" min="0.01" step="0.01" required defaultValue={food ? food.price / 100 : undefined} /></Field>
    <Field label="Cooking time (seconds)"><input className={inputClass} name="seconds" type="number" min="0" step="any" required defaultValue={food?.cook_seconds} /></Field>
    <label className="text-sm"><input className="mr-2" name="available" type="checkbox" defaultChecked={food?.is_available ?? true} />Available</label>
  </>;
}

function OptionFields({ option }: { option?: Customization }) {
  return <>
    <Field label="Option name"><input className={inputClass} name="name" required maxLength={50} defaultValue={option?.name} /></Field>
    <Field label="Additional price (PKR)"><input className={inputClass} name="price" type="number" step="0.01" required defaultValue={option ? option.price_delta / 100 : 0} /></Field>
    <label className="text-sm"><input className="mr-2" name="required" type="checkbox" defaultChecked={option?.is_required ?? false} />Required</label>
    {option && <label className="text-sm"><input className="mr-2" name="active" type="checkbox" defaultChecked={option.is_active} />Active</label>}
  </>;
}

async function loadInventory() {
  const [ingredients, foods] = await Promise.all([api.getIngredients(), api.adminFoods()]);
  return { ingredients, foods: foods.filter((food) => !food.is_soft_deleted) };
}

export function InventoryPanel() {
  const panel = usePanel(loadInventory);
  const [foodId, setFoodId] = useState("");
  const { data, busy, run } = panel;

  function saveIngredient(event: FormEvent<HTMLFormElement>, id?: string) {
    const form = event.currentTarget;
    const values = formValues(event);
    const stock = {
      name: String(values.get("name")).trim(), unit: String(values.get("unit")).trim(),
      current_stock: Number(values.get("stock")), minimum_stock: Number(values.get("minimum")), is_active: values.has("active"),
    };
    void run(() => id ? api.updateIngredient(id, stock) : api.createIngredient(stock))
      .then((ok) => { if (ok && !id) form.reset(); });
  }

  return <div className="space-y-5">
    <Feedback {...panel} loading={!data} />
    {data && <>
      <section className={boxClass}>
        <h2 className="mb-3 text-lg font-semibold">Ingredients</h2>
        <form className="grid items-end gap-2 sm:grid-cols-3" onSubmit={saveIngredient}>
          <Field label="Ingredient name"><input className={inputClass} name="name" required maxLength={50} /></Field>
          <Field label="Unit"><input className={inputClass} name="unit" required maxLength={20} placeholder="g, ml, pcs" /></Field>
          <StockFields />
          <button disabled={busy} className={buttonClass}>Add ingredient</button>
        </form>
        {data.ingredients.length === 0 && <p className="mt-2 text-sm text-zinc-600">No ingredients yet.</p>}
        {data.ingredients.map((ingredient) => <details key={ingredient.id} className="mt-3 border-t pt-2">
          <summary className="cursor-pointer">
            {ingredient.name} · {ingredient.current_stock} {ingredient.unit}
            {ingredient.is_active && ingredient.current_stock <= ingredient.minimum_stock && <span className="ml-2 text-amber-800">Low stock</span>}
            {!ingredient.is_active && " (inactive)"}
          </summary>
          <form key={JSON.stringify(ingredient)} className="mt-2 grid items-end gap-2 sm:grid-cols-4" onSubmit={(event) => saveIngredient(event, ingredient.id)}>
            <Field label="Ingredient name"><input className={inputClass} name="name" required maxLength={50} defaultValue={ingredient.name} /></Field>
            <Field label="Unit"><input className={inputClass} name="unit" required maxLength={20} defaultValue={ingredient.unit} /></Field>
            <StockFields ingredient={ingredient} />
            <button disabled={busy} className={buttonClass}>Save ingredient</button>
          </form>
        </details>)}
      </section>
      <section className={boxClass}>
        <h2 className="mb-3 text-lg font-semibold">Recipes</h2>
        {data.foods.length === 0 || data.ingredients.length === 0
          ? <p>Add an ingredient and a dish to configure a recipe.</p>
          : <Field label="Dish"><select className={inputClass} value={foodId} onChange={(event) => setFoodId(event.target.value)}>
            <option value="">Select a dish</option>
            {data.foods.map((food) => <option key={food.id} value={food.id}>{food.name}</option>)}
          </select></Field>}
        {foodId && <RecipePanel key={foodId} foodId={foodId} ingredients={data.ingredients} />}
      </section>
    </>}
  </div>;
}

function StockFields({ ingredient }: { ingredient?: Ingredient }) {
  return <>
    <Field label="Current stock"><input className={inputClass} name="stock" type="number" min="0" required defaultValue={ingredient?.current_stock ?? 0} /></Field>
    <Field label="Minimum stock"><input className={inputClass} name="minimum" type="number" min="0" required defaultValue={ingredient?.minimum_stock ?? 0} /></Field>
    <label className="text-sm"><input className="mr-2" name="active" type="checkbox" defaultChecked={ingredient?.is_active ?? true} />Active</label>
  </>;
}

function RecipePanel({ foodId, ingredients }: { foodId: string; ingredients: Ingredient[] }) {
  const load = useCallback(() => api.getRecipe(foodId), [foodId]);
  const panel = usePanel(load);
  return <div className="mt-3 space-y-2">
    <Feedback {...panel} loading={!panel.data} />
    {panel.data && <RecipeForm key={JSON.stringify(panel.data)} initial={panel.data} ingredients={ingredients}
      busy={panel.busy} save={(recipes) => panel.run(() => api.saveRecipe(foodId, recipes), "Recipe saved.")} />}
  </div>;
}

function RecipeForm({ initial, ingredients, busy, save }: {
  initial: Recipe[]; ingredients: Ingredient[]; busy: boolean; save: (recipes: Recipe[]) => Promise<boolean>;
}) {
  const [rows, setRows] = useState(initial);
  function update(index: number, patch: Partial<Recipe>) {
    setRows((previous) => previous.map((row, position) => index === position ? { ...row, ...patch } : row));
  }
  return <form className="space-y-2" onSubmit={(event) => { event.preventDefault(); void save(rows); }}>
    {rows.map((row, index) => <div key={index} className="grid items-end gap-2 sm:grid-cols-5">
      <Field label="Ingredient"><select className={inputClass} value={row.ingredient_id} required
        onChange={(event) => update(index, { ingredient_id: event.target.value })}>
        <option value="">Select ingredient</option>
        {ingredients.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.unit})</option>)}
      </select></Field>
      {([["Base quantity", "base_quantity", 1], ["Per portion increment", "adjust_per_portion", 0],
        ["Per customization", "adjust_per_customization", 0]] as const).map(([label, key, minimum]) =>
        <Field key={key} label={label}><input className={inputClass} type="number" min={minimum} required
          value={row[key]} onChange={(event) => update(index, { [key]: Number(event.target.value) })} /></Field>)}
      <button type="button" className="text-sm text-red-700" onClick={() => setRows((previous) => previous.filter((_, position) => position !== index))}>Remove row</button>
    </div>)}
    <div className="flex gap-3">
      <button type="button" disabled={busy || rows.length >= 100} onClick={() => setRows((previous) => [...previous, {
        ingredient_id: "", base_quantity: 1, adjust_per_portion: 0, adjust_per_customization: 0,
      }])}>Add ingredient row</button>
      <button disabled={busy || rows.length === 0} className={buttonClass}>Save recipe</button>
    </div>
  </form>;
}
