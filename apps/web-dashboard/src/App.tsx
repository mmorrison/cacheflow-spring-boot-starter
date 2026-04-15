import React, { useState, useEffect } from 'react'
import { LayoutDashboard, Newspaper, Signal, Settings, HelpCircle, Activity, Globe, Zap, Users, LogOut, User, Search } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import PaperclipPanel from './components/PaperclipPanel'
import { ContentService } from './services/api'
import { AuthService } from './services/auth'

const data = [
  { name: 'Mon', value: 400 },
  { name: 'Tue', value: 300 },
  { name: 'Wed', value: 500 },
  { name: 'Thu', value: 280 },
  { name: 'Fri', value: 590 },
  { name: 'Sat', value: 800 },
  { name: 'Sun', value: 700 },
]

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [session, setSession] = useState<any>(null)
  const [content, setContent] = useState<any[]>([])
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [isSearching, setIsSearching] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchCategory, setSearchCategory] = useState('')
  const [searchTags, setSearchTags] = useState<string[]>([])

  useEffect(() => {
    const init = async () => {
      const sess = await AuthService.getWhoAmI()
      setSession(sess)
      
      try {
        const items = await ContentService.getContent()
        setContent(items)
      } catch (err) {
        console.error("Failed to fetch content", err)
      }
      
      setLoading(false)
    }
    init()
  }, [])

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!searchQuery.trim() && !searchCategory && searchTags.length === 0) return
    
    setIsSearching(true)
    try {
      const response = await ContentService.searchContent({ 
        q: searchQuery,
        category: searchCategory || undefined,
        tags: searchTags.length > 0 ? searchTags : undefined
      })
      setSearchResults(response.items || [])
    } catch (err) {
      console.error("Search failed", err)
    } finally {
      setIsSearching(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#0a0a14] text-[#9b4dff]">
        <Zap className="animate-bounce w-12 h-12" />
      </div>
    )
  }

  return (
    <div className="flex h-screen bg-[#0a0a14] text-[#f0f0f5]">
      {/* Sidebar */}
      <aside className="w-64 bg-[#05050a] border-r border-white/5 flex flex-col">
        <div className="p-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-[#9b4dff] flex items-center justify-center shadow-[0_0_15px_rgba(155,77,255,0.4)]">
              <Zap className="text-white w-6 h-6" />
            </div>
            <span className="font-bold text-xl tracking-tight">RiftBound Hub</span>
          </div>
        </div>

        <nav className="flex-1 px-4 py-4 space-y-2">
          <NavItem 
            icon={<LayoutDashboard size={20} />} 
            label="Dashboard" 
            active={activeTab === 'dashboard'} 
            onClick={() => setActiveTab('dashboard')} 
          />
          <NavItem 
            icon={<Search size={20} />} 
            label="Search" 
            active={activeTab === 'search'} 
            onClick={() => setActiveTab('search')} 
          />
          <NavItem 
            icon={<Newspaper size={20} />} 
            label="Content Engine" 
            active={activeTab === 'content'} 
            onClick={() => setActiveTab('content')} 
          />
          <NavItem 
            icon={<Signal size={20} />} 
            label="Strategy Signals" 
            active={activeTab === 'signals'} 
            onClick={() => setActiveTab('signals')} 
          />
          <NavItem 
            icon={<Users size={20} />} 
            label="Paperclip Tasks" 
            active={activeTab === 'tasks'} 
            onClick={() => setActiveTab('tasks')} 
          />
        </nav>

        <div className="px-4 py-6 border-t border-white/5 space-y-4">
          {session ? (
            <div className="flex items-center justify-between px-4 py-2 bg-white/5 rounded-xl">
              <div className="flex items-center gap-2">
                <User size={16} className="text-[#9b4dff]" />
                <span className="text-xs font-medium truncate max-w-[100px]">
                  {session.identity.traits.email || 'User'}
                </span>
              </div>
              <button onClick={() => AuthService.logout()} className="text-[#a0a0b0] hover:text-[#ff1744]">
                <LogOut size={16} />
              </button>
            </div>
          ) : (
            <button 
              onClick={() => AuthService.login()}
              className="w-full py-2 px-4 bg-[#9b4dff] hover:bg-[#b070ff] text-white rounded-lg text-sm font-bold transition-colors"
            >
              Sign In
            </button>
          )}
          <div className="space-y-2">
            <NavItem icon={<Settings size={20} />} label="Settings" />
            <NavItem icon={<HelpCircle size={20} />} label="Help" />
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto p-8">
        <header className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-extrabold tracking-tight">
            {activeTab === 'dashboard' ? 'Overview' : activeTab.charAt(0).toUpperCase() + activeTab.slice(1)}
          </h1>
          <div className="flex gap-4">
             <div className="flex items-center gap-2 bg-[#151525] px-4 py-2 rounded-full border border-white/10">
                <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></div>
                <span className="text-sm font-medium">Content Engine: Active</span>
             </div>
          </div>
        </header>

        {activeTab === 'dashboard' && (
          <div className="space-y-8">
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <StatCard title="Active Sources" value="12" icon={<Globe className="text-[#00e5ff]" />} change="+2 today" />
              <StatCard title="New Signals" value="156" icon={<Signal className="text-[#9b4dff]" />} change="+12% from yesterday" />
              <StatCard title="Processed Items" value="1,240" icon={<Activity className="text-[#ff00ff]" />} change="+240 today" />
              <StatCard title="Uptime" value="99.9%" icon={<Zap className="text-yellow-400" />} change="Last 30 days" />
            </div>

            {/* Chart Area */}
            <div className="rift-card p-6">
              <h3 className="text-lg font-bold mb-6">Traffic & Activity</h3>
              <div className="h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data}>
                    <defs>
                      <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#9b4dff" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="#9b4dff" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                    <XAxis dataKey="name" stroke="#a0a0b0" fontSize={12} tickLine={false} axisLine={false} />
                    <YAxis stroke="#a0a0b0" fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#151525', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                      itemStyle={{ color: '#f0f0f5' }}
                    />
                    <Area type="monotone" dataKey="value" stroke="#9b4dff" fillOpacity={1} fill="url(#colorValue)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'search' && (
          <div className="space-y-8">
            <div className="rift-card p-6">
              <form onSubmit={handleSearch} className="space-y-6">
                <div className="flex gap-4">
                  <div className="relative flex-1">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#a0a0b0]" size={18} />
                    <input 
                      type="text" 
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search strategy, news, lore..." 
                      className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-10 pr-4 focus:outline-none focus:border-[#9b4dff] transition-colors"
                    />
                  </div>
                  <button 
                    type="submit"
                    disabled={isSearching}
                    className="bg-[#9b4dff] hover:bg-[#b070ff] disabled:opacity-50 text-white font-bold px-8 py-3 rounded-xl transition-all shadow-[0_0_15px_rgba(155,77,255,0.2)]"
                  >
                    {isSearching ? 'Searching...' : 'Search'}
                  </button>
                </div>

                <div className="space-y-4">
                  <div className="flex flex-wrap gap-2 items-center">
                    <span className="text-xs font-bold text-[#a0a0b0] uppercase tracking-wider mr-2">Category:</span>
                    {[
                      { id: '', label: 'All' },
                      { id: 'strategy', label: 'Strategy' },
                      { id: 'news', label: 'News' },
                      { id: 'lore', label: 'Lore' },
                      { id: 'tournaments', label: 'Tournaments' },
                      { id: 'beginner_guide', label: 'Beginner' }
                    ].map(cat => (
                      <button
                        key={cat.id}
                        type="button"
                        onClick={() => setSearchCategory(cat.id)}
                        className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-all border ${
                          searchCategory === cat.id
                          ? 'bg-[#9b4dff] border-[#9b4dff] text-white shadow-[0_0_10px_rgba(155,77,255,0.3)]'
                          : 'bg-white/5 border-white/10 text-[#a0a0b0] hover:border-[#9b4dff]/50'
                        }`}
                      >
                        {cat.label}
                      </button>
                    ))}
                  </div>

                  <div className="flex flex-wrap gap-2 items-center">
                    <span className="text-xs font-bold text-[#a0a0b0] uppercase tracking-wider mr-2">Tags:</span>
                    {['deck', 'meta', 'leak', 'guide', 'beginner', 'competitive'].map(tag => (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => {
                          if (searchTags.includes(tag)) {
                            setSearchTags(searchTags.filter(t => t !== tag))
                          } else {
                            setSearchTags([...searchTags, tag])
                          }
                        }}
                        className={`px-3 py-1 rounded text-[10px] uppercase font-bold tracking-wider transition-all border ${
                          searchTags.includes(tag)
                          ? 'bg-[#9b4dff]/10 border-[#9b4dff] text-[#9b4dff]'
                          : 'bg-white/5 border-white/5 text-[#606070] hover:border-white/10'
                        }`}
                      >
                        {tag}
                      </button>
                    ))}
                    {searchTags.length > 0 && (
                      <button 
                        type="button"
                        onClick={() => setSearchTags([])}
                        className="text-[10px] text-[#ff1744] font-bold uppercase tracking-wider hover:underline ml-2"
                      >
                        Clear
                      </button>
                    )}
                  </div>
                </div>
              </form>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {searchResults.length > 0 ? (
                searchResults.map((item: any) => (
                  <div key={item.id} className="rift-card p-4 flex justify-between items-center group hover:border-[#9b4dff]/50 transition-all">
                    <div className="flex gap-4 items-center">
                      <div className="w-12 h-12 bg-white/5 rounded flex items-center justify-center group-hover:bg-[#9b4dff]/10 transition-colors">
                        <Zap className="text-[#a0a0b0] group-hover:text-[#9b4dff]" />
                      </div>
                      <div>
                        <h4 className="font-bold group-hover:text-[#9b4dff] transition-colors">{item.title}</h4>
                        <div className="flex gap-3 text-xs text-[#a0a0b0] mt-1">
                          <span className="bg-white/5 px-2 py-0.5 rounded uppercase font-bold text-[10px] tracking-wider border border-white/5">{item.category || 'General'}</span>
                          <span>Source: {item.source || 'RiftBound Hub'}</span>
                          {item.author && <span>By: {item.author}</span>}
                        </div>
                      </div>
                    </div>
                    <a 
                      href={item.url} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="px-6 py-2 rounded-lg bg-[#9b4dff]/10 hover:bg-[#9b4dff] text-[#9b4dff] hover:text-white border border-[#9b4dff]/20 transition-all font-medium"
                    >
                      View
                    </a>
                  </div>
                ))
              ) : searchQuery && !isSearching ? (
                <div className="text-center py-20 bg-white/5 rounded-3xl border border-dashed border-white/10">
                  <div className="w-16 h-16 bg-white/5 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Search className="text-[#a0a0b0]" size={32} />
                  </div>
                  <h3 className="text-xl font-bold mb-2">No results found</h3>
                  <p className="text-[#a0a0b0]">Try different keywords or filters</p>
                </div>
              ) : !searchQuery ? (
                <div className="text-center py-20 bg-white/5 rounded-3xl border border-dashed border-white/10">
                  <div className="w-16 h-16 bg-[#9b4dff]/10 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Zap className="text-[#9b4dff]" size={32} />
                  </div>
                  <h3 className="text-xl font-bold mb-2">Ready to search the Rift?</h3>
                  <p className="text-[#a0a0b0]">Enter keywords above to find strategy guides, lore, and news.</p>
                </div>
              ) : null}
            </div>
          </div>
        )}

        {activeTab === 'tasks' && (
          <div className="rift-card p-6 bg-transparent border-none">
             <PaperclipPanel />
          </div>
        )}

        {activeTab === 'content' && (
          <div className="space-y-6">
             <div className="grid grid-cols-1 gap-4">
               {content.length > 0 ? (
                 content.map((item: any) => (
                   <div key={item.id} className="rift-card p-4 flex justify-between items-center">
                      <div className="flex gap-4 items-center">
                         <div className="w-12 h-12 bg-white/5 rounded flex items-center justify-center">
                            <Newspaper className="text-[#a0a0b0]" />
                         </div>
                         <div>
                            <h4 className="font-bold">{item.title}</h4>
                            <p className="text-sm text-[#a0a0b0]">Source: {item.source_name || 'RiftBound Hub'} • {new Date(item.published_at).toLocaleString()}</p>
                         </div>
                      </div>
                      <a 
                        href={item.url} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 transition-colors"
                      >
                         View Source
                      </a>
                   </div>
                 ))
               ) : (
                 [1,2,3,4,5].map(i => (
                  <div key={i} className="rift-card p-4 flex justify-between items-center opacity-50">
                     <div className="flex gap-4 items-center">
                        <div className="w-12 h-12 bg-white/5 rounded flex items-center justify-center">
                           <Newspaper className="text-[#a0a0b0]" />
                        </div>
                        <div>
                           <h4 className="font-bold italic text-[#a0a0b0]">Empty Content Slot {i} (Awaiting API)</h4>
                           <p className="text-sm text-[#a0a0b0]">Source: --- • ---</p>
                        </div>
                     </div>
                  </div>
                ))
               )}
             </div>
          </div>
        )}
      </main>
    </div>
  )
}


const NavItem = ({ icon, label, active = false, onClick }: any) => (
  <button 
    onClick={onClick}
    className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
      active 
      ? 'bg-[#9b4dff]/10 text-[#9b4dff] font-semibold border border-[#9b4dff]/20' 
      : 'text-[#a0a0b0] hover:bg-white/5 hover:text-[#f0f0f5]'
    }`}
  >
    {icon}
    <span>{label}</span>
  </button>
)

const StatCard = ({ title, value, icon, change }: any) => (
  <div className="rift-card p-6">
    <div className="flex justify-between items-start mb-4">
      <div className="p-2 rounded-lg bg-white/5">
        {icon}
      </div>
      <span className="text-xs text-green-400 font-medium bg-green-400/10 px-2 py-1 rounded">
        {change}
      </span>
    </div>
    <h4 className="text-[#a0a0b0] text-sm font-medium mb-1">{title}</h4>
    <p className="text-2xl font-bold">{value}</p>
  </div>
)

export default App
