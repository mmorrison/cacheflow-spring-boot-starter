package com.riftbound.webhook.service

import com.riftbound.webhook.model.User
import io.cacheflow.spring.annotation.CacheFlow
import io.cacheflow.spring.annotation.CacheFlowEvict
import jakarta.validation.Validator
import org.slf4j.LoggerFactory
import org.springframework.stereotype.Service
import org.springframework.validation.annotation.Validated

@Service
@Validated
class UserValidationService(
    private val validator: Validator
) {
    
    private val logger = LoggerFactory.getLogger(UserValidationService::class.java)
    
    /**
     * Validates a User object using bean validation and custom business rules
     * Cached with dependency tracking for user-related operations
     */
    @CacheFlow(
        key = "'user-validation:' + #user?.id",
        dependsOn = ["user-validation", "user-data", "discord-users"],
        tags = ["user-validation", "discord"],
        ttl = 1800L, // 30 minutes for validation results
        versioned = true
    )
    fun validateUser(user: User?): ValidationResult {
        val result = ValidationResult()
        
        if (user == null) {
            result.addError("User object cannot be null")
            return result
        }
        
        // Perform bean validation
        val violations = validator.validate(user)
        violations.forEach { violation ->
            result.addError("${violation.propertyPath}: ${violation.message}")
        }
        
        // Perform custom business validation
        validateBusinessRules(user, result)
        
        if (result.isValid()) {
            logger.debug("User validation passed for user: {}", user.username)
        } else {
            logger.warn("User validation failed for user: {}. Errors: {}", 
                       user.username, result.errors)
        }
        
        return result
    }
    
    /**
     * Converts Discord user data to our User model with validation
     * Cached to avoid repeated conversion and validation of the same Discord user
     */
    @CacheFlow(
        key = "'discord-user-validation:' + #discordUser?.id",
        dependsOn = ["user-validation", "user-data", "discord-users", "discord-user-conversion"],
        tags = ["discord-user-validation", "user-conversion"],
        ttl = 3600L, // 1 hour for Discord user conversions
        versioned = true
    )
    fun validateAndConvertFromDiscord(discordUser: com.riftbound.webhook.model.DiscordUser?): ValidationResult {
        val result = ValidationResult()
        
        if (discordUser == null) {
            result.addError("Discord user cannot be null")
            return result
        }
        
        val user = User().apply {
            id = discordUser.id
            username = sanitizeUsername(discordUser.username)
            displayName = discordUser.globalName ?: discordUser.username
            discriminator = discordUser.discriminator
            avatar = discordUser.avatar
            status = User.AccountStatus.ACTIVE
        }
        
        // Validate the converted user
        return validateUser(user)
    }
    
    /**
     * Cache username validation results to avoid repeated sanitization and reserved checks
     */
    @CacheFlow(
        key = "'username-validation:' + #username",
        dependsOn = ["user-validation", "username-validation"],
        tags = ["username-validation"],
        ttl = 7200L, // 2 hours for username validation (rarely changes)
        versioned = false
    )
    fun validateUsername(username: String?): ValidationResult {
        val result = ValidationResult()
        
        if (username.isNullOrBlank()) {
            result.addError("Username cannot be null or blank")
            return result
        }
        
        // Check if username is reserved
        if (isReservedUsername(username)) {
            result.addError("Username '$username' is reserved")
        }
        
        // Check username format
        if (!username.matches(Regex("^[a-zA-Z0-9_]+$"))) {
            result.addError("Username can only contain letters, numbers, and underscores")
        }
        
        // Check username length
        if (username.length < 2 || username.length > 32) {
            result.addError("Username must be between 2 and 32 characters")
        }
        
        return result
    }
    
    /**
     * Cache email domain validation results
     */
    @CacheFlow(
        key = "'email-domain-validation:' + #email?.split('@')[1]",
        dependsOn = ["user-validation", "email-validation"],
        tags = ["email-domain-validation"],
        ttl = 14400L, // 4 hours for email domain validation (rarely changes)
        versioned = false
    )
    fun validateEmailDomain(email: String?): ValidationResult {
        val result = ValidationResult()
        
        if (email.isNullOrBlank()) {
            return result // No email provided is valid
        }
        
        if (!email.contains("@")) {
            result.addError("Invalid email format")
            return result
        }
        
        if (!isAllowedEmailDomain(email)) {
            result.addError("Email domain not allowed")
        }
        
        return result
    }
    
    private fun validateBusinessRules(user: User, result: ValidationResult) {
        // Check if username is reserved (cached)
        val usernameResult = validateUsername(user.username)
        if (!usernameResult.isValid()) {
            result.errors.addAll(usernameResult.errors)
        }
        
        // Check if email domain is allowed (cached)
        if (!user.email.isNullOrBlank()) {
            val emailResult = validateEmailDomain(user.email)
            if (!emailResult.isValid()) {
                result.errors.addAll(emailResult.errors)
            }
        }
        
        // Check if discriminator is valid for Discord users
        if (!user.discriminator.isNullOrBlank()) {
            if (!user.discriminator.matches(Regex("\\d{4}"))) {
                result.addError("Discriminator must be exactly 4 digits")
            }
        }
        
        // Check reputation score boundaries
        user.reputationScore?.let { score ->
            if (score < 0 || score > 1000) {
                result.addError("Reputation score must be between 0 and 1000")
            }
        }
    }
    
    private fun sanitizeUsername(username: String?): String {
        return username?.let {
            // Remove any special characters except alphanumeric and underscore
            it.replace(Regex("[^a-zA-Z0-9_]"), "_")
        } ?: "unknown"
    }
    
    private fun isReservedUsername(username: String?): Boolean {
        username ?: return false
        
        // List of reserved usernames
        val reserved = setOf(
            "admin", "administrator", "mod", "moderator", "bot", "system",
            "riftbound", "official", "support", "help", "community"
        )
        
        return username.lowercase() in reserved
    }
    
    private fun isAllowedEmailDomain(email: String): Boolean {
        if (!email.contains("@")) return false
        
        val domain = email.split("@")[1].lowercase()
        
        // Allow common email providers
        val allowedDomains = setOf(
            "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
            "icloud.com", "protonmail.com", "tutanota.com"
        )
        
        return allowedDomains.any { domain.endsWith(it) }
    }
    
    /**
     * Invalidate all user-related caches when user data changes
     */
    @CacheFlowEvict(
        tags = ["user-validation", "discord-user-validation", "username-validation", "email-domain-validation"],
        dependsOn = ["user-validation", "user-data", "discord-users"]
    )
    fun evictUserValidationCaches() {
        logger.debug("All user validation caches have been evicted")
    }
    
    /**
     * Invalidate caches for a specific user
     */
    @CacheFlowEvict(
        patterns = [
            "'user-validation:' + #userId",
            "'discord-user-validation:' + #userId",
            "'username-validation:' + #username"
        ],
        tags = ["user-validation", "discord-user-validation"],
        dependsOn = ["user-validation", "user-data"]
    )
    fun evictUserCache(userId: String, username: String) {
        logger.debug("User caches evicted for user: {}", userId)
    }
    
    /**
     * Simple result object for validation
     */
    data class ValidationResult(
        val errors: MutableSet<String> = mutableSetOf()
    ) {
        fun addError(error: String) {
            errors.add(error)
        }
        
        fun isValid(): Boolean = errors.isEmpty()
        
        fun getErrorString(): String = errors.joinToString(", ")
    }
}