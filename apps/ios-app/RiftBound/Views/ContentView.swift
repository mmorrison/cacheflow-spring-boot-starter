import SwiftUI

struct ProfileView: View {
    @EnvironmentObject var authManager: AuthManager
    
    var body: some View {
        NavigationView {
            ZStack {
                Theme.Colors.background.ignoresSafeArea()
                
                VStack(spacing: Theme.Spacing.xl) {
                    Image(systemName: "person.crop.circle.fill")
                        .resizable()
                        .frame(width: 100, height: 100)
                        .foregroundColor(Theme.Colors.primary)
                    
                    if let user = authManager.currentUser {
                        Text(user.email)
                            .font(.title2)
                            .foregroundColor(Theme.Colors.text)
                    }
                    
                    Spacer()
                    
                    Button(action: { authManager.logout() }) {
                        Text("Logout")
                            .fontWeight(.bold)
                            .frame(maxWidth: .infinity)
                            .padding()
                            .background(Theme.Colors.error)
                            .foregroundColor(.white)
                            .cornerRadius(8)
                    }
                    .padding()
                }
                .padding()
            }
            .navigationTitle("Profile")
        }
    }
}

struct ContentView: View {
    @EnvironmentObject var authManager: AuthManager
    
    var body: some View {
        Group {
            if authManager.isAuthenticated {
                TabView {
                    FeedView()
                        .tabItem {
                            Label("Hub", systemImage: "bolt.fill")
                        }
                    
                    SearchView()
                        .tabItem {
                            Label("Search", systemImage: "magnifyingglass")
                        }
                    
                    ProfileView()
                        .tabItem {
                            Label("Profile", systemImage: "person.fill")
                        }
                }
                .accentColor(Theme.Colors.primary)
            } else {
                LoginView()
            }
        }
        .onAppear {
            authManager.checkSession()
        }
    }
}
