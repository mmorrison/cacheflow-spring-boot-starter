import SwiftUI

struct Theme {
    struct Colors {
        static let primary = Color(hex: "#9b4dff")
        static let primaryLight = Color(hex: "#b070ff")
        static let primaryDark = Color(hex: "#7b3dcc")
        static let secondary = Color(hex: "#00e5ff")
        static let accent = Color(hex: "#ff00ff")
        
        static let background = Color(hex: "#0a0a14")
        static let backgroundDarker = Color(hex: "#05050a")
        
        static let surface = Color(hex: "#151525")
        static let surfaceElevated = Color(hex: "#1e1e30")
        
        static let text = Color(hex: "#f0f0f5")
        static let textMuted = Color(hex: "#a0a0b0")
        static let textDisabled = Color(hex: "#606070")
        
        static let success = Color(hex: "#00c853")
        static let warning = Color(hex: "#ffab00")
        static let error = Color(hex: "#ff1744")
        static let info = Color(hex: "#2979ff")
    }
    
    struct Spacing {
        static let xs: CGFloat = 4
        static let sm: CGFloat = 8
        static let md: CGFloat = 12
        static let lg: CGFloat = 16
        static let xl: CGFloat = 24
        static let xxl: CGFloat = 32
    }
}

extension Color {
    init(hex: String) {
        let hex = hex.trimmingCharacters(in: CharacterSet.alphanumerics.inverted)
        var int: UInt64 = 0
        Scanner(string: hex).scanHexInt64(&int)
        let a, r, g, b: UInt64
        switch hex.count {
        case 3: // RGB (12-bit)
            (a, r, g, b) = (255, (int >> 8) * 17, (int >> 4 & 0xF) * 17, (int & 0xF) * 17)
        case 6: // RGB (24-bit)
            (a, r, g, b) = (255, int >> 16, int >> 8 & 0xFF, int & 0xFF)
        case 8: // ARGB (32-bit)
            (a, r, g, b) = (int >> 24, int >> 16 & 0xFF, int >> 8 & 0xFF, int & 0xFF)
        default:
            (a, r, g, b) = (1, 1, 1, 0)
        }

        self.init(
            .sRGB,
            red: Double(r) / 255,
            green: Double(g) / 255,
            blue: Double(b) / 255,
            opacity: Double(a) / 255
        )
    }
}
