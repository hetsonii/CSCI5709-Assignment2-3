import { Link, useNavigate } from "react-router-dom";
import { clearSession, getCurrentUser } from "../api";

export default function Nav() {
  const navigate = useNavigate();
  const user = getCurrentUser();

  function handleLogout() {
    clearSession();
    navigate("/login");
  }

  return (
    <nav className="nav">
      <Link to="/groups" className="nav-brand">
        LEDGR &middot; Split Studio
      </Link>
      <div className="nav-links">
        {user ? (
          <>
            <span className="nav-user">{user.email}</span>
            <button onClick={handleLogout}>Log out</button>
          </>
        ) : (
          <>
            <Link to="/login">Log in</Link>
            <Link to="/register">Register</Link>
          </>
        )}
      </div>
    </nav>
  );
}
