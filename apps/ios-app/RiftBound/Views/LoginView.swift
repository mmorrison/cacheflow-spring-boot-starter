import SwiftUI

struct LoginView: View {
    @EnvironmentObject var authManager: AuthManager
    @State private var email = ""
    @State private var password = ""
    @State private var isRegistering = false
    
    var body: some View {
        NavigationView {
            ZStack {
                Theme.Colors.background.ignoresSafeArea()
                
                VStack(spacing: Theme.Spacing.xl) {
                    Image(systemName: "bolt.shield.fill")
                        .font(.system(size: 80))
                        .foregroundColor(Theme.Colors.primary)
                        .padding(.bottom, Theme.Spacing.xl)
                    
                    Text(isRegistering ? "Create your Portal" : "Access the Rift")
                        .font(.title)
                        .fontWeight(.bold)
                        .foregroundColor(Theme.Colors.text)
                    
                    VStack(spacing: Theme.Spacing.md) {
                        TextField("Email Address", text: $email)
                            .padding()
                            .background(Theme.Colors.surface)
                            .cornerRadius(8)
                            .foregroundColor(Theme.Colors.text)
                            .keyboardType(.emailAddress)
                            .autocapitalization(.none)
                        
                        SecureField("Password", text: $password)
                            .padding()
                            .background(Theme.Colors.surface)
                            .cornerRadius(8)
                            .foregroundColor(Theme.Colors.text)
                    }
                    
                    if let error = authManager.authError {
                        Text(error)
                            .foregroundColor(Theme.Colors.error)
                            .font(.caption)
                    }
                    
                    Button(action: {
                        if isRegistering {
                            authManager.register(email: email, password: password)
                        } else {
                            authManager.login(email: email, password: password)
                        }
                    }) {
                        HStack {
                            if authManager.isLoading {
                                ProgressView()
                                    .progressViewStyle(CircularProgressViewStyle(tint: .white))
                                    .padding(.trailing, 8)
                            }
                            Text(isRegistering ? "Register" : "Login")
                                .fontWeight(.bold)
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Theme.Colors.primary)
                        .foregroundColor(.white)
                        .cornerRadius(8)
                    }
                    .disabled(authManager.isLoading || email.isEmpty || password.isEmpty)
                    
                    Button(action: { isRegistering.toggle() }) {
                        Text(isRegistering ? "Already have an account? Login" : "New to RiftBound? Register")
                            .font(.caption)
                            .foregroundColor(Theme.Colors.secondary)
                    }
                }
                .padding(Theme.Spacing.xxl)
            }
            .navigationBarHidden(true)
        }
    }
}
