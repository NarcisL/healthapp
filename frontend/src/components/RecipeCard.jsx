import { useState } from "react";
import { rateRecipe, token } from "../api";

export default function RecipeCard({ recipe, myAllergens = [] }) {
  const [portions, setPortions] = useState(recipe.base_portions);
  const [rating, setRating] = useState(recipe.my_rating || 0);
  const [avg, setAvg] = useState(recipe.avg_rating);
  const [count, setCount] = useState(recipe.rating_count);
  const warns = (recipe.allergens || []).filter((a) => myAllergens.includes(a));

  const rate = async (stars) => {
    if (!token()) return;
    try {
      const updated = await rateRecipe(recipe.id, stars);
      setRating(stars);
      if (updated) {
        setAvg(updated.avg_rating);
        setCount(updated.rating_count);
      }
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="recipe-card">
      <h3>{recipe.title}</h3>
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
      <div className="rating">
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
