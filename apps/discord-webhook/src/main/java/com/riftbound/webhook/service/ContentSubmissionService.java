package com.riftbound.webhook.service;

import com.riftbound.webhook.model.DiscordWebhookEvent;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Service
public class ContentSubmissionService {
    
    private static final Logger logger = LoggerFactory.getLogger(ContentSubmissionService.class);
    
    @Autowired
    private CacheService cacheService;
    
    // Patterns for detecting URLs in messages
    private static final Pattern URL_PATTERN = Pattern.compile(
        "(https?://(?:www\\.|(?!www))[a-zA-Z0-9][a-zA-Z0-9-]+[a-zA-Z0-9]\\.[^\\s]{2,}|www\\.[a-zA-Z0-9][a-zA-Z0-9-]+[a-zA-Z0-9]\\.[^\\s]{2,}|https?://(?:www\\.|(?!www))[a-zA-Z0-9]+\\.[^\\s]{2,}|www\\.[a-zA-Z0-9]+\\.[^\\s]{2,})");
    
    private static final Pattern YOUTUBE_PATTERN = Pattern.compile(
        "(?:https?:\\/\\/)?(?:www\\.)?(?:youtube\\.com\\/(?:[^\\/]+\\/.+\\/|(?:v|e(?:mbed)?)\\/|.*[?&]v=)|youtu\\.be\\/)([^\"&?\\/\\s]{11})");
    
    private static final Pattern TWITCH_PATTERN = Pattern.compile(
        "(?:https?:\\/\\/)?(?:www\\.)?twitch\\.tv\\/videos\\/(\\d+)");
    
    /**
     * Process a content submission from Discord
     */
    public ContentSubmissionResult processContentSubmission(DiscordWebhookEvent event) {
        if (!isContentSubmission(event)) {
            return ContentSubmissionResult.notContent();
        }
        
        String submissionId = UUID.randomUUID().toString();
        logger.info("Processing content submission: {} from user: {}", 
                   submissionId, event.getAuthor() != null ? event.getAuthor().getUsername() : "unknown");
        
        // Extract content details
        ContentSubmission submission = new ContentSubmission();
        submission.setId(submissionId);
        submission.setDiscordEventId(String.valueOf(event.getId()));
        submission.setChannelId(event.getChannelId());
        submission.setUserId(event.getAuthor() != null ? event.getAuthor().getId() : "unknown");
        submission.setUsername(event.getAuthor() != null ? event.getAuthor().getUsername() : "unknown");
        submission.setContent(event.getContent());
        submission.setTimestamp(LocalDateTime.now());
        submission.setStatus(SubmissionStatus.PENDING);
        
        // Analyze and categorize content
        analyzeContent(submission);
        
        // Store in cache
        cacheService.updateContentSubmission(submissionId, submission);
        
        logger.info("Content submission processed: {}, type: {}", 
                   submissionId, submission.getType());
        
        return ContentSubmissionResult.success(submission);
    }
    
    /**
     * Check if the event represents a content submission
     */
    public boolean isContentSubmission(DiscordWebhookEvent event) {
        if (event == null || event.getContent() == null || event.getContent().isEmpty()) {
            return false;
        }
        
        String content = event.getContent().toLowerCase();
        
        // Check for content submission keywords
        boolean hasKeywords = content.contains("submit") || 
                             content.contains("content") ||
                             content.contains("article") ||
                             content.contains("video") ||
                             content.contains("guide");
        
        // Check for URLs (potential content links)
        boolean hasUrls = URL_PATTERN.matcher(content).find();
        
        return hasKeywords || hasUrls;
    }
    
    /**
     * Analyze and categorize the content
     */
    private void analyzeContent(ContentSubmission submission) {
        String content = submission.getContent().toLowerCase();
        
        // Check for YouTube links
        Matcher youtubeMatcher = YOUTUBE_PATTERN.matcher(content);
        if (youtubeMatcher.find()) {
            submission.setType(ContentType.VIDEO);
            submission.setVideoId(youtubeMatcher.group(1));
            submission.setPlatform("YouTube");
            return;
        }
        
        // Check for Twitch links
        Matcher twitchMatcher = TWITCH_PATTERN.matcher(content);
        if (twitchMatcher.find()) {
            submission.setType(ContentType.VIDEO);
            submission.setVideoId(twitchMatcher.group(1));
            submission.setPlatform("Twitch");
            return;
        }
        
        // Check for other URLs
        Matcher urlMatcher = URL_PATTERN.matcher(content);
        if (urlMatcher.find()) {
            String url = urlMatcher.group();
            if (url.contains("article") || content.contains("article")) {
                submission.setType(ContentType.ARTICLE);
            } else if (url.contains("guide") || content.contains("guide")) {
                submission.setType(ContentType.GUIDE);
            } else if (url.contains("deck") || content.contains("deck")) {
                submission.setType(ContentType.DECK_TECH);
            } else {
                submission.setType(ContentType.GENERAL);
            }
            submission.setUrl(url);
        } else {
            // No URLs found, check content type based on keywords
            if (content.contains("strategy") || content.contains("tips")) {
                submission.setType(ContentType.GUIDE);
            } else if (content.contains("deck") || content.contains("build")) {
                submission.setType(ContentType.DECK_TECH);
            } else if (content.contains("news") || content.contains("announcement")) {
                submission.setType(ContentType.NEWS);
            } else {
                submission.setType(ContentType.GENERAL);
            }
        }
        
        // Set priority based on content type and keywords
        setPriority(submission, content);
    }
    
    /**
     * Set priority for the submission
     */
    private void setPriority(ContentSubmission submission, String content) {
        int priority = 5; // Default priority
        
        // Higher priority for certain content types
        if (submission.getType() == ContentType.DECK_TECH) {
            priority = 3;
        } else if (submission.getType() == ContentType.VIDEO) {
            priority = 2;
        }
        
        // Adjust priority based on keywords
        if (content.contains("meta") || content.contains("best") || content.contains("top")) {
            priority = Math.max(1, priority - 1); // Increase priority
        }
        
        if (content.contains("meme") || content.contains("funny")) {
            priority = Math.min(5, priority + 1); // Decrease priority
        }
        
        submission.setPriority(priority);
    }
    
    /**
     * Content submission result object
     */
    public static class ContentSubmissionResult {
        private final boolean isContent;
        private final ContentSubmission submission;
        
        private ContentSubmissionResult(boolean isContent, ContentSubmission submission) {
            this.isContent = isContent;
            this.submission = submission;
        }
        
        public static ContentSubmissionResult success(ContentSubmission submission) {
            return new ContentSubmissionResult(true, submission);
        }
        
        public static ContentSubmissionResult notContent() {
            return new ContentSubmissionResult(false, null);
        }
        
        public boolean isContent() { return isContent; }
        public ContentSubmission getSubmission() { return submission; }
    }
    
    /**
     * Content submission model
     */
    public static class ContentSubmission {
        private String id;
        private String discordEventId;
        private String channelId;
        private String userId;
        private String username;
        private String content;
        private ContentType type;
        private String platform;
        private String url;
        private String videoId;
        private int priority;
        private SubmissionStatus status;
        private LocalDateTime timestamp;
        
        // Getters and Setters
        public String getId() { return id; }
        public void setId(String id) { this.id = id; }
        
        public String getDiscordEventId() { return discordEventId; }
        public void setDiscordEventId(String discordEventId) { this.discordEventId = discordEventId; }
        
        public String getChannelId() { return channelId; }
        public void setChannelId(String channelId) { this.channelId = channelId; }
        
        public String getUserId() { return userId; }
        public void setUserId(String userId) { this.userId = userId; }
        
        public String getUsername() { return username; }
        public void setUsername(String username) { this.username = username; }
        
        public String getContent() { return content; }
        public void setContent(String content) { this.content = content; }
        
        public ContentType getType() { return type; }
        public void setType(ContentType type) { this.type = type; }
        
        public String getPlatform() { return platform; }
        public void setPlatform(String platform) { this.platform = platform; }
        
        public String getUrl() { return url; }
        public void setUrl(String url) { this.url = url; }
        
        public String getVideoId() { return videoId; }
        public void setVideoId(String videoId) { this.videoId = videoId; }
        
        public int getPriority() { return priority; }
        public void setPriority(int priority) { this.priority = priority; }
        
        public SubmissionStatus getStatus() { return status; }
        public void setStatus(SubmissionStatus status) { this.status = status; }
        
        public LocalDateTime getTimestamp() { return timestamp; }
        public void setTimestamp(LocalDateTime timestamp) { this.timestamp = timestamp; }
    }
    
    /**
     * Content types enum
     */
    public enum ContentType {
        VIDEO, ARTICLE, GUIDE, DECK_TECH, NEWS, GENERAL
    }
    
    /**
     * Submission status enum
     */
    public enum SubmissionStatus {
        PENDING, REVIEWED, APPROVED, REJECTED
    }
}