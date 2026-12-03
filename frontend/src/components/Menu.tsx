import type { CartMap, Product } from "../types";

interface Props {
  products: Product[];
  cart: CartMap;
  addToCart: (id: number) => void;
  removeFromCart: (id: number) => void;
}

export default function Menu({ products, cart, addToCart, removeFromCart }: Props) {
  const grouped: Record<string, Product[]> = {};
  for (const p of products) {
    (grouped[p.category] ??= []).push(p);
  }

  return (
    <div className="menu">
      {Object.entries(grouped).map(([cat, items]) => (
        <section key={cat}>
          <h2 className="cat-title">{cat}</h2>
          <div className="grid">
            {items.map((p) => {
              const qty: number = cart[p.id] ?? 0;
              return (
                <div key={p.id} className="card">
                  <div className="emoji">{p.image}</div>
                  <div className="name">{p.name}</div>
                  <div className="desc">{p.description}</div>
                  <div className="meta">
                    <span className="price">{p.price} ₽</span>
                    <span className="time">⏱ {p.prep_time}с</span>
                  </div>
                  <div className="controls">
                    {qty > 0 && (
                      <>
                        <button onClick={() => removeFromCart(p.id)}>−</button>
                        <span>{qty}</span>
                      </>
                    )}
                    <button className="add" onClick={() => addToCart(p.id)}>
                      +
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}