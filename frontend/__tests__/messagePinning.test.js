/**
 * messagePinning.test.js
 * TDD tests for message pinning functionality
 * 
 * Acceptance Criteria:
 * - User can pin/unpin any message
 * - Pinned messages are visually highlighted OR shown in a separate section
 * - Pinned messages remain available during the session
 * - No duplication occurs in pinned list
 */

import {
  createMessagePinManager,
  pinMessage,
  unpinMessage,
  isPinned,
  getPinnedMessages,
  clearAllPins,
} from '../src/lib/messagePinning.mjs';

describe('Message Pinning Functionality', () => {
  let pinManager;

  beforeEach(() => {
    pinManager = createMessagePinManager();
  });

  describe('Pin/Unpin Operations', () => {
    test('should pin a message with a valid message ID', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Hello' };
      const result = pinManager.pin(message);
      
      expect(result).toBe(true);
      expect(pinManager.isPinned('msg-1')).toBe(true);
    });

    test('should unpin a message that is currently pinned', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Hello' };
      pinManager.pin(message);
      
      const result = pinManager.unpin('msg-1');
      
      expect(result).toBe(true);
      expect(pinManager.isPinned('msg-1')).toBe(false);
    });

    test('should return false when trying to unpin a message that is not pinned', () => {
      const result = pinManager.unpin('msg-not-pinned');
      
      expect(result).toBe(false);
    });

    test('should return false when trying to pin the same message twice', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Hello' };
      const result1 = pinManager.pin(message);
      const result2 = pinManager.pin(message);
      
      expect(result1).toBe(true);
      expect(result2).toBe(false); // Already pinned
    });

    test('should handle pinning both user and assistant messages', () => {
      const userMessage = { id: 'msg-1', role: 'user', text: 'Question' };
      const assistantMessage = { id: 'msg-2', role: 'assistant', text: 'Answer' };
      
      pinManager.pin(userMessage);
      pinManager.pin(assistantMessage);
      
      expect(pinManager.isPinned('msg-1')).toBe(true);
      expect(pinManager.isPinned('msg-2')).toBe(true);
    });
  });

  describe('Pinned Messages Retrieval', () => {
    test('should return empty array when no messages are pinned', () => {
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned).toEqual([]);
      expect(pinned.length).toBe(0);
    });

    test('should return all pinned messages with their original data intact', () => {
      const msg1 = { id: 'msg-1', role: 'user', text: 'First question' };
      const msg2 = { id: 'msg-2', role: 'assistant', text: 'First answer', sources: [] };
      const msg3 = { id: 'msg-3', role: 'user', text: 'Second question' };
      
      pinManager.pin(msg1);
      pinManager.pin(msg2);
      pinManager.pin(msg3);
      
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned.length).toBe(3);
      expect(pinned).toContainEqual(msg1);
      expect(pinned).toContainEqual(msg2);
      expect(pinned).toContainEqual(msg3);
    });

    test('should maintain order of pinning', () => {
      const messages = [
        { id: 'msg-1', role: 'user', text: 'First' },
        { id: 'msg-2', role: 'user', text: 'Second' },
        { id: 'msg-3', role: 'user', text: 'Third' },
      ];
      
      messages.forEach(msg => pinManager.pin(msg));
      
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned[0].id).toBe('msg-1');
      expect(pinned[1].id).toBe('msg-2');
      expect(pinned[2].id).toBe('msg-3');
    });

    test('should exclude unpinned messages from pinned messages list', () => {
      const msg1 = { id: 'msg-1', role: 'user', text: 'Keep this' };
      const msg2 = { id: 'msg-2', role: 'user', text: 'Remove this' };
      
      pinManager.pin(msg1);
      pinManager.pin(msg2);
      pinManager.unpin('msg-2');
      
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned.length).toBe(1);
      expect(pinned[0].id).toBe('msg-1');
    });
  });

  describe('No Duplication', () => {
    test('should not have duplicate pinned messages', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      
      pinManager.pin(message);
      pinManager.pin(message); // Try to pin again
      
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned.length).toBe(1);
      expect(pinned.filter(m => m.id === 'msg-1').length).toBe(1);
    });

    test('should handle concurrent pin operations without duplication', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      
      // Simulate concurrent attempts
      pinManager.pin(message);
      pinManager.pin(message);
      pinManager.pin(message);
      
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned.length).toBe(1);
    });
  });

  describe('Session Persistence', () => {
    test('should keep pinned messages throughout the session', () => {
      const messages = [
        { id: 'msg-1', role: 'user', text: 'Question 1' },
        { id: 'msg-2', role: 'assistant', text: 'Answer 1' },
        { id: 'msg-3', role: 'user', text: 'Question 2' },
      ];
      
      messages.forEach(msg => pinManager.pin(msg));
      
      // Simulate new messages arriving
      const newMessage = { id: 'msg-4', role: 'assistant', text: 'Answer 2' };
      
      // Pinned messages should still exist
      const pinned1 = pinManager.getPinnedMessages();
      expect(pinned1.length).toBe(3);
      
      // Add a new pinned message
      pinManager.pin(newMessage);
      
      const pinned2 = pinManager.getPinnedMessages();
      expect(pinned2.length).toBe(4);
      
      // Original pinned messages should still be there
      expect(pinned2.some(m => m.id === 'msg-1')).toBe(true);
      expect(pinned2.some(m => m.id === 'msg-2')).toBe(true);
      expect(pinned2.some(m => m.id === 'msg-3')).toBe(true);
    });

    test('should clear all pins when explicitly requested', () => {
      const messages = [
        { id: 'msg-1', role: 'user', text: 'Q1' },
        { id: 'msg-2', role: 'assistant', text: 'A1' },
      ];
      
      messages.forEach(msg => pinManager.pin(msg));
      let pinned = pinManager.getPinnedMessages();
      expect(pinned.length).toBe(2);
      
      pinManager.clearAll();
      
      pinned = pinManager.getPinnedMessages();
      expect(pinned.length).toBe(0);
    });
  });

  describe('Edge Cases', () => {
    test('should handle messages with missing or undefined IDs gracefully', () => {
      const message = { role: 'user', text: 'No ID' };
      
      // Should not throw error
      expect(() => pinManager.pin(message)).not.toThrow();
    });

    test('should handle messages with additional metadata', () => {
      const message = {
        id: 'msg-1',
        role: 'assistant',
        text: 'Answer',
        sources: [{ title: 'Source 1', url: 'https://example.com' }],
        timestamp: Date.now(),
        customData: { priority: 'high' }
      };
      
      pinManager.pin(message);
      const pinned = pinManager.getPinnedMessages();
      
      expect(pinned[0]).toEqual(message);
      expect(pinned[0].sources).toEqual(message.sources);
      expect(pinned[0].customData).toEqual(message.customData);
    });

    test('should handle pinning maximum reasonable number of messages', () => {
      const maxMessages = 100;
      
      for (let i = 0; i < maxMessages; i++) {
        const message = { id: `msg-${i}`, role: 'user', text: `Message ${i}` };
        pinManager.pin(message);
      }
      
      const pinned = pinManager.getPinnedMessages();
      expect(pinned.length).toBe(maxMessages);
    });
  });

  describe('Integration Tests', () => {
    test('should work with complete pin-unpin-repin cycle', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Cycling test' };
      
      // Pin
      expect(pinManager.pin(message)).toBe(true);
      expect(pinManager.isPinned('msg-1')).toBe(true);
      
      // Unpin
      expect(pinManager.unpin('msg-1')).toBe(true);
      expect(pinManager.isPinned('msg-1')).toBe(false);
      
      // Re-pin
      expect(pinManager.pin(message)).toBe(true);
      expect(pinManager.isPinned('msg-1')).toBe(true);
    });

    test('should maintain pinned state across multiple operations', () => {
      const messages = [
        { id: 'msg-1', role: 'user', text: 'Q1' },
        { id: 'msg-2', role: 'assistant', text: 'A1' },
        { id: 'msg-3', role: 'user', text: 'Q2' },
      ];
      
      // Pin first and last
      pinManager.pin(messages[0]);
      pinManager.pin(messages[2]);
      
      // Verify state
      expect(pinManager.getPinnedMessages().length).toBe(2);
      
      // Pin middle one
      pinManager.pin(messages[1]);
      expect(pinManager.getPinnedMessages().length).toBe(3);
      
      // Unpin middle
      pinManager.unpin('msg-2');
      expect(pinManager.getPinnedMessages().length).toBe(2);
      
      // Verify remaining are still pinned
      expect(pinManager.isPinned('msg-1')).toBe(true);
      expect(pinManager.isPinned('msg-3')).toBe(true);
    });
  });

  describe('Factory Function', () => {
    test('should create independent pin managers', () => {
      const manager1 = createMessagePinManager();
      const manager2 = createMessagePinManager();
      
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      
      manager1.pin(message);
      
      expect(manager1.isPinned('msg-1')).toBe(true);
      expect(manager2.isPinned('msg-1')).toBe(false);
    });
  });

  describe('Exported Helper Functions', () => {
    test('pinMessage helper function should work correctly', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      const manager = createMessagePinManager();
      
      pinMessage(manager, message);
      
      expect(manager.isPinned('msg-1')).toBe(true);
    });

    test('unpinMessage helper function should work correctly', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      const manager = createMessagePinManager();
      
      manager.pin(message);
      unpinMessage(manager, 'msg-1');
      
      expect(manager.isPinned('msg-1')).toBe(false);
    });

    test('getPinnedMessages helper function should work correctly', () => {
      const message = { id: 'msg-1', role: 'user', text: 'Test' };
      const manager = createMessagePinManager();
      
      manager.pin(message);
      const pinned = getPinnedMessages(manager);
      
      expect(pinned.length).toBe(1);
      expect(pinned[0]).toEqual(message);
    });
  });
});
