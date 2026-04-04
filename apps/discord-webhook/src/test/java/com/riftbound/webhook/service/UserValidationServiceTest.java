package com.riftbound.webhook.service;

import com.riftbound.webhook.model.DiscordUser;
import com.riftbound.webhook.model.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.validation.beanvalidation.LocalValidatorFactoryBean;

import jakarta.validation.Validator;

import static org.junit.jupiter.api.Assertions.*;

class UserValidationServiceTest {
    
    private UserValidationService userValidationService;
    private Validator validator;
    
    @BeforeEach
    void setUp() {
        // Create a validator for testing
        LocalValidatorFactoryBean validatorFactory = new LocalValidatorFactoryBean();
        validatorFactory.afterPropertiesSet();
        validator = validatorFactory.getValidator();
        
        userValidationService = new UserValidationService(validator);
    }
    
    @Test
    void testValidUser() {
        User user = new User();
        user.setId("user123");
        user.setUsername("testuser");
        user.setEmail("test@example.com");
        user.setDisplayName("Test User");
        user.setDiscriminator("1234");
        
        var result = userValidationService.validateUser(user);
        assertTrue(result.isValid(), "Valid user should pass validation");
    }
    
    @Test
    void testNullUser() {
        var result = userValidationService.validateUser(null);
        assertFalse(result.isValid(), "Null user should fail validation");
        assertTrue(result.getErrors().contains("User object cannot be null"));
    }
    
    @Test
    void testInvalidUsername() {
        User user = new User();
        user.setId("user123");
        user.setUsername("a"); // Too short
        
        var result = userValidationService.validateUser(user);
        assertFalse(result.isValid(), "User with short username should fail validation");
    }
    
    @Test
    void testReservedUsername() {
        User user = new User();
        user.setId("user123");
        user.setUsername("admin"); // Reserved username
        
        var result = userValidationService.validateUser(user);
        assertFalse(result.isValid(), "User with reserved username should fail validation");
        assertTrue(result.getErrors().stream()
            .anyMatch(error -> error.contains("reserved")));
    }
    
    @Test
    void testInvalidDiscriminator() {
        User user = new User();
        user.setId("user123");
        user.setUsername("testuser");
        user.setDiscriminator("abc"); // Not 4 digits
        
        var result = userValidationService.validateUser(user);
        assertFalse(result.isValid(), "User with invalid discriminator should fail validation");
    }
    
    @Test
    void testValidDiscordUserConversion() {
        DiscordUser discordUser = new DiscordUser();
        discordUser.setId("discord123");
        discordUser.setUsername("DiscordUser");
        discordUser.setDiscriminator("1337");
        discordUser.setGlobalName("Discord User");
        
        var result = userValidationService.validateAndConvertFromDiscord(discordUser);
        assertTrue(result.isValid(), "Valid Discord user should convert successfully");
    }
    
    @Test
    void testNullDiscordUser() {
        var result = userValidationService.validateAndConvertFromDiscord(null);
        assertFalse(result.isValid(), "Null Discord user should fail validation");
        assertTrue(result.getErrors().contains("Discord user cannot be null"));
    }
}