package com.riftbound.webhook.service;

import com.riftbound.webhook.model.User;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.validation.annotation.Validated;

import jakarta.validation.Validator;
import jakarta.validation.ConstraintViolation;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@Validated
public class UserValidationService {
    
    private static final Logger logger = LoggerFactory.getLogger(UserValidationService.class);
    
    private final Validator validator;
    
    public UserValidationService(Validator validator) {
        this.validator = validator;
    }
    
    /**
     * Validates a User object using bean validation and custom business rules
     */
    public ValidationResult validateUser(User user) {
        ValidationResult result = new ValidationResult();
        
        if (user == null) {
            result.addError("User object cannot be null");
            return result;
        }
        
        // Perform bean validation
        Set<ConstraintViolation<User>> violations = validator.validate(user);
        violations.forEach(violation -> 
            result.addError(violation.getPropertyPath() + ": " + violation.getMessage())
        );
        
        // Perform custom business validation
        validateBusinessRules(user, result);
        
        if (result.isValid()) {
            logger.debug("User validation passed for user: {}", user.getUsername());
        } else {
            logger.warn("User validation failed for user: {}. Errors: {}", 
                       user.getUsername(), result.getErrors());
        }
        
        return result;
    }
    
    /**
     * Converts Discord user data to our User model with validation
     */
    public ValidationResult validateAndConvertFromDiscord(com.riftbound.webhook.model.DiscordUser discordUser) {
        ValidationResult result = new ValidationResult();
        
        if (discordUser == null) {
            result.addError("Discord user cannot be null");
            return result;
        }
        
        User user = new User();
        
        // Map Discord user to our User model
        user.setId(discordUser.getId());
        user.setUsername(sanitizeUsername(discordUser.getUsername()));
        user.setDisplayName(discordUser.getGlobalName() != null ? 
                          discordUser.getGlobalName() : discordUser.getUsername());
        user.setDiscriminator(discordUser.getDiscriminator());
        user.setAvatar(discordUser.getAvatar());
        user.setStatus(User.AccountStatus.ACTIVE);
        
        // Validate the converted user
        return validateUser(user);
    }
    
    private void validateBusinessRules(User user, ValidationResult result) {
        // Check if username is reserved
        if (isReservedUsername(user.getUsername())) {
            result.addError("Username '" + user.getUsername() + "' is reserved");
        }
        
        // Check if email domain is allowed (if email is provided)
        if (user.getEmail() != null && !user.getEmail().isEmpty()) {
            if (!isAllowedEmailDomain(user.getEmail())) {
                result.addError("Email domain not allowed");
            }
        }
        
        // Check if discriminator is valid for Discord users
        if (user.getDiscriminator() != null && !user.getDiscriminator().isEmpty()) {
            if (!user.getDiscriminator().matches("\\d{4}")) {
                result.addError("Discriminator must be exactly 4 digits");
            }
        }
        
        // Check reputation score boundaries
        if (user.getReputationScore() != null) {
            if (user.getReputationScore() < 0 || user.getReputationScore() > 1000) {
                result.addError("Reputation score must be between 0 and 1000");
            }
        }
    }
    
    private String sanitizeUsername(String username) {
        if (username == null) return "unknown";
        
        // Remove any special characters except alphanumeric and underscore
        return username.replaceAll("[^a-zA-Z0-9_]", "_");
    }
    
    private boolean isReservedUsername(String username) {
        if (username == null) return false;
        
        // List of reserved usernames
        String[] reserved = {
            "admin", "administrator", "mod", "moderator", "bot", "system",
            "riftbound", "official", "support", "help", "community"
        };
        
        String lowerUsername = username.toLowerCase();
        for (String reservedName : reserved) {
            if (lowerUsername.equals(reservedName)) {
                return true;
            }
        }
        return false;
    }
    
    private boolean isAllowedEmailDomain(String email) {
        if (email == null || !email.contains("@")) return false;
        
        String domain = email.split("@")[1].toLowerCase();
        
        // Allow common email providers
        String[] allowedDomains = {
            "gmail.com", "yahoo.com", "outlook.com", "hotmail.com",
            "icloud.com", "protonmail.com", "tutanota.com"
        };
        
        for (String allowedDomain : allowedDomains) {
            if (domain.endsWith(allowedDomain)) {
                return true;
            }
        }
        
        return false;
    }
    
    /**
     * Simple result object for validation
     */
    public static class ValidationResult {
        private Set<String> errors;
        
        public ValidationResult() {
            this.errors = new java.util.HashSet<>();
        }
        
        public void addError(String error) {
            this.errors.add(error);
        }
        
        public Set<String> getErrors() {
            return errors;
        }
        
        public boolean isValid() {
            return errors.isEmpty();
        }
        
        public String getErrorString() {
            return String.join(", ", errors);
        }
    }
}