
import './Sidebar.css'

function Sidebar({ user, activePage, onNavigate, onLogout }) {
  const role = user?.role

  const menus = {
    admin: [
      { label: 'Dashboard', page: 'dashboard', icon: '▦' },
      { label: 'All Tickets', page: 'all-tickets', icon: '▤' },
      { label: 'Teams', page: 'teams', icon: '♧' },
      { label: 'SLA Monitoring', page: 'sla', icon: '◷' },
      { label: 'AI Insights', page: 'ai-insights', icon: '✧' },
      { label: 'Settings', page: 'settings', icon: '⚙' }
    ],
    employee: [
      { label: 'Dashboard', page: 'dashboard', icon: '▦' },
      { label: 'Create Ticket', page: 'create-ticket', icon: '+' },
      { label: 'My Tickets', page: 'my-tickets', icon: '◷' }
    ],
    support_engineer: [
      { label: 'Dashboard', page: 'dashboard', icon: '▦' },
      { label: 'Assigned Tickets', page: 'assigned-tickets', icon: '▤' },
      { label: 'SLA Monitoring', page: 'sla', icon: '◷' },
      { label: 'AI Insights', page: 'ai-insights', icon: '✧' }
    ]
  }

  const currentMenu = menus[role] || menus.employee

  const roleLabels = {
    admin: 'Administrator',
    employee: 'Employee',
    support_engineer: 'Support Engineer'
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">I</div>
        <div>
          <h2>IntelliDesk</h2>
          <span>AI SERVICE DESK</span>
        </div>
      </div>

      <div className="sidebar-menu">
        <p className="menu-heading">WORKSPACE</p>

        {currentMenu.map((item) => (
          <button
            key={item.page}
            className={`menu-item ${activePage === item.page ? 'active' : ''}`}
            onClick={() => onNavigate(item.page)}
          >
            <span>{item.icon}</span>
            {item.label}
          </button>
        ))}
      </div>

      <div className="sidebar-profile">
        <div className="profile-avatar">
          {user?.full_name?.charAt(0)?.toUpperCase() || 'U'}
        </div>
        <div>
          <h4>{user?.full_name || 'User'}</h4>
          <span>{roleLabels[role] || 'User'}</span>
        </div>
      </div>

      <button className="logout-button" onClick={onLogout}>
        ↪ Logout
      </button>
    </aside>
  )
}

export default Sidebar
