package com.riftbound.webhook.model

import jakarta.validation.constraints.*
import java.time.LocalDateTime

data class User(
    @field:NotNull(message = "User ID cannot be null")
    @field:NotBlank(message = "User ID cannot be blank")
    var id: String? = null,
    
    @field:NotNull(message = "Username cannot be null")
    @field:NotBlank(message = "Username cannot be blank")
    @field:Size(min = 2, max = 32, message = "Username must be between 2 and 32 characters")
    @field:Pattern(regexp = "^[a-zA-Z0-9_]+$", message = "Username can only contain letters, numbers, and underscores")
    var username: String? = null,
    
    @field:Email(message = "Invalid email format")
    @field:Size(max = 100, message = "Email must be less than 100 characters")
    var email: String? = null,
    
    @field:Size(max = 50, message = "Display name must be less than 50 characters")
    var displayName: String? = null,
    
    @field:Size(max = 20, message = "Discriminator must be less than 20 characters")
    var discriminator: String? = null,
    
    var avatar: String? = null,
    
    @field:Min(value = 0, message = "Reputation score cannot be negative")
    @field:Max(value = 1000, message = "Reputation score cannot exceed 1000")
    var reputationScore: Int? = 0,
    
    @field:NotNull(message = "Account status cannot be null")
    var status: AccountStatus = AccountStatus.ACTIVE,
    
    var createdAt: LocalDateTime? = null,
    var updatedAt: LocalDateTime? = null
) {
    enum class AccountStatus {
        ACTIVE, INACTIVE, SUSPENDED, BANNED
    }
}