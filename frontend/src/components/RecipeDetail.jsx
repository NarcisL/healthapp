import { useState } from "react";
import { rateRecipe, token } from "../api";

export default function RecipeDetail({ recipe, myAllergens = [], onClose, onRated }) {
  const [portions, setPortions] = useState(recipe.base_portions);
  const [rating, setRating] = useState(recipe.my_rating || 0);
  const [avg, setAvg] = useState(recipe.avg_rating);
  const [count, setCount] = useState(recipe.rating_count);
  const factor = portions / (recipe.base_portions || 1);
  const warns = (recipe.allergens || []).filter((a) => myAllergens.includes(a));

  const rate = async (stars) => {
    if (!token()) return;
    try {
      const updated = await rateRecipe(recipe.id, stars);
      setRating(stars);
      if (updated) {
        setAvg(updated.avg_rating);
        setCount(updated.rating_count);
        onRated?.(updated);
      }
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="detail-modal">
      <button className="btn ghost small" onClick={onClose}>← Back</button>
      <h1>{recipe.title}</h1>
      {recipe.image_url && (
        <img className="recipe-img" src={recipe.image_url} alt={recipe.title} />
      )}
      <p className="sub">{recipe.description}</p>

      <div className="tags">
        {(recipe.tags || []).map((t) => (
          <span key={t} className="tag">{t}</span>
        ))}
      </div>
      {warns.length > 0 && (
        <div className="allergy-warn">Warning - contains: {warns.join(", ")}</div>
      )}

      <div className="portions">
        <label>Portions: </label>
        <input
          type="number"
          min="1"
          value={portions}
          onChange={(e) => setPortions(Math.max(1, Number(e.target.value)))}
        />
        <span className="sub"> (base {recipe.base_portions})</span>
      </div>

      <h3 style={{ marginTop: 16 }}>Ingredients</h3>
      {(recipe.ingredients || []).length === 0 && <p className="sub">No ingredients listed.</p>}
      {(recipe.ingredients || []).map((ing, i) => (
        <div key={i} className="ingredient-row">
          <span>{ing.name}</span>
          <span>{Math.round((ing.quantity || 0) * factor * 100) / 100} {ing.unit}</span>
        </div>
      ))}

      <h3 style={{ marginTop: 16 }}>Instructions</h3>
      <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.5 }}>
        {recipe.instructions || "No instructions provided."}
      </p>

      <div className="rating" style={{ marginTop: 16 }}>
        {[1, 2, 3, 4, 5].map((s) => (
          <span
            key={s}
            className={`star ${s <= rating ? "on" : ""}`}
            onClick={() => rate(s)}
          >★</span>
        ))}
        <span className="sub"> {avg ?? "-"} ({count})</span>
      </div>
    </div>
  );
}
