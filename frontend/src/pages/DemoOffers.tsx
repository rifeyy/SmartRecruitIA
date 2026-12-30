import { useEffect, useState } from "react";
import { BriefcaseBusiness } from "lucide-react";

type Offer = { id: number; title: string; place: string; detail: string };
const endpoint = "https://xgdtbobguimlpdgilmsk.supabase.co/rest/v1/sr_demo_offers";
// Public browser identifier. PostgreSQL enforces read-only access and publication.
const apikey = "sb_publishable_R5hYANN-Eo3QsPBNb799eg_Cm1qjrKf";

export default function DemoOffers() {
  const [offers, setOffers] = useState<Offer[] | null>(null);
  const [query, setQuery] = useState("");
  const [selected, select] = useState(1);
  const [failed, setFailed] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const timer = setTimeout(() => controller.abort(), 10000);
    fetch(endpoint + "?select=id,title,place,detail&order=id.asc&limit=20", {
      headers: { apikey }, signal: controller.signal, credentials: "omit",
    }).then(async response => {
      if (!response.ok) throw new Error("Catalogue indisponible");
      const data = await response.json();
      if (!Array.isArray(data) || !data.every(row => Number.isInteger(row.id)
        && [row.title, row.place, row.detail].every(value => typeof value === "string")))
        throw new Error("Format inattendu");
      if (active) setOffers(data);
    }).catch(() => { if (active) setFailed(true); }).finally(() => clearTimeout(timer));
    return () => { active = false; clearTimeout(timer); controller.abort(); };
  }, [attempt]);
  const normalize = (value: string) => value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const matches = (offers ?? []).filter(o =>
    normalize(o.title + " " + o.place).includes(normalize(query.trim())));
  const offer = matches.find(o => o.id === selected) ?? matches[0];
  return (
    <div className="auth-card">
      <span className="section-tag">DÉMO · OFFRES FICTIVES</span>
      <h2>Explorer les offres</h2>
      {failed ? <div role="alert">Catalogue indisponible.{" "}
        <button type="button" onClick={() => { setFailed(false); retry(n => n + 1); }}>Réessayer</button>
      </div> : !offers ? <p role="status">Chargement des offres…</p> : <>
        <label>Poste ou ville
          <input type="search" style={{width:"100%", padding:12, marginBlock:12, borderRadius:10,
            background:"transparent", color:"inherit", border:"1px solid #8995ab"}}
            placeholder="Ex. Casablanca" value={query} onChange={e => setQuery(e.target.value)} />
        </label>
        <div className="account-choices" style={{gridTemplateColumns:"repeat(auto-fit,minmax(min(155px,100%),1fr))"}}>
          {matches.map(({ title, id }) => (
            <button key={id} aria-pressed={id === offer.id}
              className={id === offer.id ? "selected" : ""} onClick={() => select(id)}>
              <BriefcaseBusiness size={20} /> {title}
            </button>
          ))}
        </div>
        <section aria-live="polite" style={{ marginBlock: "1.5rem" }}>
          {offer ? <><h3>{offer.place}</h3><p>{offer.detail}</p></> : <p>Aucune offre trouvée.</p>}
        </section>
      </>}
      <p className="muted">Consultation seule. La connexion et le dépôt de CV sont désactivés.</p>
    </div>
  );
}
