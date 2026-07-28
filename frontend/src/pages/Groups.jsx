import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";

export default function Groups() {
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [name, setName] = useState("");
  const [memberEmails, setMemberEmails] = useState("");
  const [creating, setCreating] = useState(false);

  function loadGroups() {
    setLoading(true);
    api
      .listGroups()
      .then((res) => setGroups(res.groups))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }

  // No client-side caching yet: every mount of this page re-fetches
  // the full group list from the API, even if it was just fetched
  // seconds ago on a previous visit.
  useEffect(() => {
    loadGroups();
  }, []);

  async function handleCreate(e) {
    e.preventDefault();
    setCreating(true);
    setError("");
    try {
      await api.createGroup({
        name,
        memberEmails: memberEmails
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setName("");
      setMemberEmails("");
      loadGroups();
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="page">
      <h1>Your groups</h1>
      {error && <p className="error">{error}</p>}

      <form className="card inline-form" onSubmit={handleCreate}>
        <h2>Create a group</h2>
        <label>
          Name
          <input required value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        <label>
          Member emails (comma separated)
          <input
            value={memberEmails}
            onChange={(e) => setMemberEmails(e.target.value)}
            placeholder="alice@example.com, bob@example.com"
          />
        </label>
        <button type="submit" disabled={creating}>
          {creating ? "Creating..." : "Create group"}
        </button>
      </form>

      {loading ? (
        <p>Loading groups...</p>
      ) : (
        <ul className="group-list">
          {groups.map((g) => (
            <li key={g.id}>
              <Link to={`/groups/${g.id}`}>
                <span className="group-name">{g.name}</span>
                <span className="group-meta">{g.member_count} members</span>
              </Link>
            </li>
          ))}
          {groups.length === 0 && <p>No groups yet — create one above.</p>}
        </ul>
      )}
    </div>
  );
}
