import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, getCurrentUser } from "../api";

function computeEqualShares(totalDue, memberIds) {
  const base = Math.floor((totalDue / memberIds.length) * 100) / 100;
  const shares = memberIds.map((user_id) => ({ user_id, share_amount: base }));
  const remainder = Math.round((totalDue - base * memberIds.length) * 100) / 100;
  shares[shares.length - 1].share_amount = Math.round((shares[shares.length - 1].share_amount + remainder) * 100) / 100;
  return shares;
}

export default function GroupDetail() {
  const { groupId } = useParams();
  const currentUser = getCurrentUser();

  const [group, setGroup] = useState(null);
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [description, setDescription] = useState("");
  const [totalAmount, setTotalAmount] = useState("");
  const [taxAmount, setTaxAmount] = useState("0");
  const [tipAmount, setTipAmount] = useState("0");
  const [paidBy, setPaidBy] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function loadAll() {
    setLoading(true);
    setError("");
    // Two separate round-trips, every time this page is visited — no
    // client-side cache yet, so navigating away and back always
    // re-fetches both the group and its full expense list from the API.
    Promise.all([api.getGroup(groupId), api.listExpenses(groupId)])
      .then(([groupRes, expensesRes]) => {
        setGroup(groupRes);
        setExpenses(expensesRes.expenses);
        if (!paidBy && groupRes.members.length > 0) {
          setPaidBy(currentUser?.id || groupRes.members[0].user_id);
        }
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groupId]);

  async function handleAddExpense(e) {
    e.preventDefault();
    if (!group) return;
    setSubmitting(true);
    setError("");
    try {
      const total = parseFloat(totalAmount);
      const tax = parseFloat(taxAmount) || 0;
      const tip = parseFloat(tipAmount) || 0;
      const memberIds = group.members.map((m) => m.user_id);
      const shares = computeEqualShares(total + tax + tip, memberIds);

      await api.createExpense(groupId, {
        description,
        total_amount: total,
        paid_by: paidBy,
        split_mode: "equal",
        tax_amount: tax,
        tip_amount: tip,
        discount_amount: 0,
        shares,
      });

      setDescription("");
      setTotalAmount("");
      setTaxAmount("0");
      setTipAmount("0");
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading && !group) return <div className="page">Loading group...</div>;
  if (error && !group) return <div className="page error">{error}</div>;
  if (!group) return null;

  return (
    <div className="page">
      <p>
        <Link to="/groups">&larr; All groups</Link>
      </p>
      <h1>{group.name}</h1>
      <p className="hint">{group.members.length} members</p>
      {error && <p className="error">{error}</p>}

      <form className="card inline-form" onSubmit={handleAddExpense}>
        <h2>Add an expense</h2>
        <label>
          Description
          <input required value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <label>
          Total amount
          <input
            type="number"
            step="0.01"
            min="0.01"
            required
            value={totalAmount}
            onChange={(e) => setTotalAmount(e.target.value)}
          />
        </label>
        <label>
          Tax
          <input type="number" step="0.01" min="0" value={taxAmount} onChange={(e) => setTaxAmount(e.target.value)} />
        </label>
        <label>
          Tip
          <input type="number" step="0.01" min="0" value={tipAmount} onChange={(e) => setTipAmount(e.target.value)} />
        </label>
        <label>
          Paid by
          <select value={paidBy} onChange={(e) => setPaidBy(e.target.value)}>
            {group.members.map((m) => (
              <option key={m.user_id} value={m.user_id}>
                {m.full_name}
              </option>
            ))}
          </select>
        </label>
        <p className="hint">Split equally across all {group.members.length} members.</p>
        <button type="submit" disabled={submitting}>
          {submitting ? "Adding..." : "Add expense"}
        </button>
      </form>

      <h2>Expenses ({expenses.length})</h2>
      <ul className="expense-list">
        {expenses.map((exp) => (
          <li key={exp.id} className="card">
            <div className="expense-header">
              <strong>{exp.description}</strong>
              <span>${exp.total_amount.toFixed(2)}</span>
            </div>
            <p className="hint">
              Paid by {group.members.find((m) => m.user_id === exp.paid_by)?.full_name || exp.paid_by} &middot;{" "}
              {new Date(exp.created_at).toLocaleString()}
            </p>
            <ul className="share-list">
              {exp.shares.map((s) => (
                <li key={s.user_id}>
                  {group.members.find((m) => m.user_id === s.user_id)?.full_name || s.user_id}: $
                  {s.share_amount.toFixed(2)}
                </li>
              ))}
            </ul>
          </li>
        ))}
        {expenses.length === 0 && <p>No expenses yet.</p>}
      </ul>
    </div>
  );
}
