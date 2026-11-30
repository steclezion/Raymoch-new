// resources/js/pages/PricingBasic.jsx
import React from "react";
import { Toaster, toast } from "sonner";

import Header from "./signup/Header.jsx";
import Footer from "./signup/Footer.jsx";

import Hero from "./sections/Hero.jsx";
import PlanCard from "./pricing/PlanCard.jsx";

export default function PricingBasic({ routes = {} }) {
  // Safe fallbacks if routes are missing
  const basicCreate =
    routes?.signup?.basic?.create?.individual || "/signup/basic/create/individual";
  const signupIndex = routes?.signup?.index || "/signup";

  // Footer safe fallbacks (so Footer links never crash)
  const r = {
    ...routes,
    privacy: routes?.privacy || "/privacy",
    terms: routes?.terms || "/terms",
    cookies: routes?.cookies || "/cookies",
    brandName: routes?.brandName || "Raymoch",
  };

  return (
    <div className="page">
      <style>{styles}</style>

      {/* ✅ Import + use Header as you requested */}
      <Header routes={r} />
      <Toaster position="top-right" />

      <Hero title="Basic Plans" subtitle="Pick a plan and explore" />

      <main className="main">
        <div className="wrap">
          <section className="grid" aria-label="Choose your Basic plan">
            <PlanCard
              id="basic"
              title="Basic"
              price="$0"
              per="per user"
              desc="Browse and keep tabs on companies. Perfect for getting started."
              features={[
                "Follow up to 20 companies",
                "Personal watchlists",
                "Weekly sector updates",
                "Private notes",
              ]}
              primaryHref={`${basicCreate}?plan=basic`}
              primaryLabel="Continue with Basic"
              backHref={signupIndex}
            />

            <PlanCard
              id="premium"
              title="Premium"
              badge="Most Popular"
              price="$9"
              per="per user"
              desc="Richer signals and more room to grow. Best for active users."
              features={[
                "Follow unlimited companies",
                "Priority sector alerts (daily)",
                "Advanced filters & saved searches",
                "Export lists to CSV",
              ]}
              onPrimaryClick={() => toast.info("Currently unavailable", { id: "premium-unavailable" })}
              primaryLabel="Continue with Premium"
              backHref={signupIndex}
            />
          </section>
        </div>
      </main>

      {/* ✅ Import + use Footer as you requested */}
      <Footer routes={r} />
    </div>
  );
}

const styles = `
:root{
  --brand-blue:#0328aeed; --brand-blue-700:#213bb1; --brand-blue-500:#041b64;
  --ink:#0f172a; --muted:#475569; --bg:#fafafa; --border:#e8e8eee0; --card:#fff;
  --shadow:0 10px 30px rgba(10,42,107,.08);
  --radius:16px;
}

*{box-sizing:border-box;margin:0;padding:0;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif}
html,body{height:100%}

/* ✅ Page layout */
.page{
  min-height:100vh;
  display:flex;
  flex-direction:column;
  background:var(--bg);
  color:var(--ink);
}
.main{ flex:1 0 auto; }

/* ✅ IMPORTANT:
   Header.jsx already injects .header/.brand/.menu styles via <style>{header_csss}</style>
   So DO NOT redefine .header/.brand/.menu here, otherwise you’ll fight CSS conflicts.
*/

/* Hero */
.hero{
  color:#0f172a;
  background:linear-gradient(180deg,#ffffff 0%, #fbfcff 40%, #f7f7fb 100%);
  border-bottom:1px solid var(--border)
}
.hero-inner{max-width:1080px;margin:0 auto;padding:42px 24px 36px}
.hero h1{font-size:2.2rem;font-weight:900}
.hero p{max-width:70ch;color:#64748b;margin-top:8px;line-height:1.55}

.wrap{width:100%;max-width:1080px;margin:0 auto;padding:24px}
.grid{display:grid;gap:18px;grid-template-columns:1fr 1fr}
@media (max-width:860px){.grid{grid-template-columns:1fr}}

.plan{
  background:var(--card);
  border:1px solid var(--border);
  border-radius:20px;
  box-shadow:var(--shadow);
  padding:22px;
  display:flex;
  flex-direction:column;
  min-height:420px;
  position:relative;
  overflow:hidden
}
.plan[data-selected="true"]{
  border-color:#c9d4ff;
  box-shadow:0 0 0 3px rgba(33,59,177,.15)
}
.plan h2{font-size:1.35rem;font-weight:900;display:flex;align-items:center;flex-wrap:wrap;gap:8px}
.price{display:flex;align-items:baseline;gap:8px;margin:10px 0 8px}
.price strong{font-size:1.9rem}
.price span{opacity:.85}
.price em{font-style:normal;font-size:.9rem;opacity:.8}
.desc{color:var(--muted);margin:6px 0 14px}
.plan .badge{
  display:inline-flex;
  align-items:center;
  background:#e9f1ea;
  border:1px solid #cbdccd;
  color:#345543;
  border-radius:999px;
  padding:3px 8px;
  font-weight:750;
  font-size:.68rem;
  line-height:1.25;
  white-space:nowrap
}

.actions{margin-top:auto;display:flex;gap:10px;flex-wrap:wrap}
.plan .primary{
  display:inline-block;
  text-decoration:none;
  background:linear-gradient(135deg,var(--brand-blue-700),var(--brand-blue-500));
  color:#fff;
  padding:12px 16px;
  border-radius:12px;
  font-weight:900;
  border:0;
  cursor:pointer
}
.plan .primary:hover{filter:brightness(1.02)}
.plan a.back{
  display:inline-grid;
  place-items:center;
  flex:0 0 44px;
  width:44px;
  min-height:44px;
  text-decoration:none;
  border:1px solid #dfd2c3;
  background:#fffdf9;
  color:#5b3825;
  border-radius:12px;
}
.plan a.back:hover{background:#f4e8d6;border-color:#ccb79e}
.plan a.back:focus-visible{outline:2px solid #9c6648;outline-offset:2px}

/* Footer */
.ft{
  margin-top:auto;
  background:#0b1020;
  color:#cbd5e1;
  font-size:.9rem;
  padding:10px 24px;
  display:flex;
  justify-content:space-between;
  align-items:center;
  border-top:1px solid #031022ff;
}
.ft a{color:#cbd5e1;margin-left:14px;text-decoration:none}
.ft a:hover{text-decoration:underline}

@media (max-width:600px){
  .ft{flex-direction:column;gap:8px;text-align:center}
}
`;
