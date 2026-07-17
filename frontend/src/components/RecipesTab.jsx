import { useEffect, useState } from "react";
import { getRecipes, getMe, getRecipe } from "../api";
import RecipeCard from "./RecipeCard";
import RecipeDetail from "./RecipeDetail";

const GOALS = ["lose_weight", "gain_muscle", "body_recomp", "maintain"];
const DIETS = ["vegan", "pescatarian", "vegetarian"];

export default function RecipesTab() {
  const [recipes, setRecipes] = useState([]);
  const [goal, setGoal] = useState("");
  const [diet, setDiet] = useState("");
  const [q, setQ] = useState("");
  const [myAllergens, setMyAllergens] = useState([]);
  const [myConditions, setMyConditions] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [openId, setOpenId] = useState(null);
  const [detail, setDetail] = useState(null);

  const openRecipe = async (id) => {
    setOpenId(id);
    try {
      setDetail(await getRecipe(id));
    } catch (e) {
      setError(e.message);
    }
  };

  const refreshDetailRating = (updated) => {
    setDetail((d) => (d ? { ...d, avg_rating: updated.avg_rating, rating_count: updated.rating_count } : d));
  };

  useEffect(() => {
    getMe()
      .then((me) => {
        setMyAllergens(me.allergies || []);
        setMyConditions(me.conditions || []);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      setError("");
      try {
        const params = {};
        if (goal) params.goal = goal;
        if (diet) params.diet = diet;
        if (q) params.q = q;
        if (myAllergens.length) params.exclude = myAllergens.join(",");
        if (myConditions.length) params.exclude_conditions = myConditions.join(",");
        setRecipes(await getRecipes(params));
      } catch (e) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [goal, diet, q, myAllergens, myConditions]);

  return (
    <div>
      <h1>Recipes</h1>
      {openId && detail ? (
        <RecipeDetail
          recipe={detail}
          myAllergens={myAllergens}
          onClose={() => setOpenId(null)}
          onRated={refreshDetailRating}
        />
      ) : (
        <>
          <input
            className="input"
            placeholder="Search..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <div className="filters">
            <select value={goal} onChange={(e) => setGoal(e.target.value)}>
              <option value="">Any goal</option>
              {GOALS.map((g) => (
                <option key={g} value={g}>{g}</option>
              ))}
            </select>
            <select value={diet} onChange={(e) => setDiet(e.target.value)}>
              <option value="">Any diet</option>
              {DIETS.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          {error && <p style={{ color: "red" }}>{error}</p>}
          {loading && <p className="sub">Loading recipes…</p>}
          {!loading && recipes.length === 0 && !error && <p className="sub">No recipes match.</p>}
          <div className="recipe-grid">
            {recipes.map((r) => (
              <RecipeCard key={r.id} recipe={r} myAllergens={myAllergens} onOpen={openRecipe} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
