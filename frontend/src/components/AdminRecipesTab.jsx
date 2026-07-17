import { useEffect, useState } from "react";
import { getRecipes, createRecipe, updateRecipe, deleteRecipe } from "../api";

const EMPTY = {
  title: "", description: "", image_url: "", instructions: "",
  base_portions: 1, ingredients: [], tags: [], allergens: [],
};

export default function AdminRecipesTab() {
  const [recipes, setRecipes] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  const load = async () => {
    try { setRecipes(await getRecipes()); }
    catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    const payload = {
      ...form,
      base_portions: Number(form.base_portions) || 1,
      tags: form.tags.length ? form.tags : [],
      allergens: form.allergens.length ? form.allergens : [],
    };
    try {
      if (editingId) {
        await updateRecipe(editingId, payload);
        setMsg("Updated");
      } else {
        await createRecipe(payload);
        setMsg("Created");
      }
      setForm(EMPTY); setEditingId(null);
      await load();
    } catch (e) { setError(e.message); }
  };

  const edit = (r) => {
    setForm({
      title: r.title, description: r.description, image_url: r.image_url,
      instructions: r.instructions, base_portions: r.base_portions,
      ingredients: r.ingredients || [], tags: r.tags || [], allergens: r.allergens || [],
    });
    setEditingId(r.id);
    setMsg("");
  };

  const remove = async (id) => {
    if (!confirm("Delete this recipe?")) return;
    setError(""); setMsg("");
    try { await deleteRecipe(id); setMsg("Deleted"); await load(); }
    catch (e) { setError(e.message); }
  };

  return (
    <div>
      <h1>Admin · Recipes</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {msg && <p className="sub">{msg}</p>}

      <form onSubmit={submit} style={{ border: "1px solid #ddd", padding: 12, borderRadius: 8, marginBottom: 16 }}>
        <h3>{editingId ? "Edit recipe" : "New recipe"}</h3>
        <input className="input" placeholder="Title" value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })} required />
        <input className="input" placeholder="Description" value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <input className="input" placeholder="Image URL" value={form.image_url}
          onChange={(e) => setForm({ ...form, image_url: e.target.value })} />
        <textarea className="input" placeholder="Instructions" value={form.instructions}
          onChange={(e) => setForm({ ...form, instructions: e.target.value })} />
        <input className="input" type="number" placeholder="Base portions" value={form.base_portions}
          onChange={(e) => setForm({ ...form, base_portions: e.target.value })} />
        <input className="input" placeholder="Tags (comma separated)" value={form.tags.join(", ")}
          onChange={(e) => setForm({ ...form, tags: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
        <input className="input" placeholder="Allergens (comma separated)" value={form.allergens.join(", ")}
          onChange={(e) => setForm({ ...form, allergens: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
        <button className="btn" type="submit">{editingId ? "Save" : "Create"}</button>
        {editingId && (
          <button className="btn ghost" type="button" onClick={() => { setForm(EMPTY); setEditingId(null); }}>Cancel</button>
        )}
      </form>

      {recipes.length === 0 && <p className="sub">No recipes.</p>}
      {recipes.map((r) => (
        <div key={r.id} className="recipe-card">
          <h3>{r.title}</h3>
          <p className="sub">{r.description}</p>
          <div className="tags">{(r.tags || []).map((t) => <span key={t} className="tag">{t}</span>)}</div>
          <button className="btn small" onClick={() => edit(r)}>Edit</button>
          <button className="btn ghost small" onClick={() => remove(r.id)}>Delete</button>
        </div>
      ))}
    </div>
  );
}
