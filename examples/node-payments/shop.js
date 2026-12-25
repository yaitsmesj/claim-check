// The code being checked. One mistake is left in on purpose: each refund is compared with
// the full payment, so several part refunds can add up to more than was paid.
export class Shop {
  constructor(provider) { this.provider = provider; this.paid = new Map(); this.done = new Map(); }

  charge(order, amount, key) {
    if (!Number.isInteger(amount) || amount <= 0) throw new RangeError("amount must be a whole number above 0");
    if (this.done.has(key)) return this.done.get(key);
    const id = this.provider.charge(order, amount);
    this.paid.set(order, (this.paid.get(order) ?? 0) + amount);
    this.done.set(key, id);
    return id;
  }

  refund(order, amount, key) {
    if (this.done.has(key)) return this.done.get(key);
    if (amount > (this.paid.get(order) ?? 0)) throw new RangeError("more than was paid");
    const id = this.provider.refund(order, amount);
    this.done.set(key, id);
    return id;
  }
}
