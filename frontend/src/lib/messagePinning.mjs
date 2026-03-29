/**
 * messagePinning.mjs
 * Message pinning manager for session-based pinned messages
 * 
 * Provides functionality to:
 * - Pin/unpin messages
 * - Query pinning state
 * - Retrieve all pinned messages
 * - Maintain pin state throughout the session
 * - Prevent duplicate pins
 */

/**
 * Creates a new message pin manager instance
 * Each manager maintains its own independent pinned messages state
 * @returns {Object} Pin manager with methods for pin operations
 */
export function createMessagePinManager() {
  const pinnedMessages = new Map(); // Using Map to maintain order and prevent duplicates
  const pinnedOrder = []; // Track order of pinning for consistent retrieval

  return {
    /**
     * Pin a message
     * @param {Object} message - Message object with id, role, text, and optional fields
     * @returns {boolean} True if pin was successful, false if already pinned
     */
    pin(message) {
      if (!message || !message.id) {
        console.warn('Message must have an id property');
        return false;
      }

      if (pinnedMessages.has(message.id)) {
        console.debug(`Message ${message.id} is already pinned`);
        return false;
      }

      pinnedMessages.set(message.id, message);
      pinnedOrder.push(message.id);
      return true;
    },

    /**
     * Unpin a message
     * @param {string} messageId - ID of the message to unpin
     * @returns {boolean} True if unpin was successful, false if not pinned
     */
    unpin(messageId) {
      if (!pinnedMessages.has(messageId)) {
        return false;
      }

      pinnedMessages.delete(messageId);
      const index = pinnedOrder.indexOf(messageId);
      if (index > -1) {
        pinnedOrder.splice(index, 1);
      }
      return true;
    },

    /**
     * Check if a message is pinned
     * @param {string} messageId - ID of the message to check
     * @returns {boolean} True if the message is pinned
     */
    isPinned(messageId) {
      return pinnedMessages.has(messageId);
    },

    /**
     * Get all pinned messages in order
     * @returns {Array<Object>} Array of pinned message objects
     */
    getPinnedMessages() {
      return pinnedOrder.map(id => pinnedMessages.get(id)).filter(msg => msg !== undefined);
    },

    /**
     * Get the total number of pinned messages
     * @returns {number} Count of pinned messages
     */
    getPinnedCount() {
      return pinnedOrder.length;
    },

    /**
     * Clear all pinned messages
     */
    clearAll() {
      pinnedMessages.clear();
      pinnedOrder.length = 0;
    },

    /**
     * Get a specific pinned message by ID
     * @param {string} messageId - ID of the message
     * @returns {Object|undefined} The pinned message or undefined if not pinned
     */
    getPinnedMessage(messageId) {
      return pinnedMessages.get(messageId);
    },

    /**
     * Toggle pin state for a message (pin if not pinned, unpin if pinned)
     * @param {Object} message - Message object
     * @returns {boolean} New pinning state (true = pinned, false = unpinned)
     */
    togglePin(message) {
      if (this.isPinned(message.id)) {
        this.unpin(message.id);
        return false;
      } else {
        this.pin(message);
        return true;
      }
    },
  };
}

/**
 * Helper function to pin a message using a pin manager
 * @param {Object} pinManager - Pin manager instance
 * @param {Object} message - Message to pin
 * @returns {boolean} Success status
 */
export function pinMessage(pinManager, message) {
  return pinManager.pin(message);
}

/**
 * Helper function to unpin a message using a pin manager
 * @param {Object} pinManager - Pin manager instance
 * @param {string} messageId - ID of message to unpin
 * @returns {boolean} Success status
 */
export function unpinMessage(pinManager, messageId) {
  return pinManager.unpin(messageId);
}

/**
 * Helper function to check if a message is pinned
 * @param {Object} pinManager - Pin manager instance
 * @param {string} messageId - ID of message to check
 * @returns {boolean} Pinning status
 */
export function isPinned(pinManager, messageId) {
  return pinManager.isPinned(messageId);
}

/**
 * Helper function to get all pinned messages
 * @param {Object} pinManager - Pin manager instance
 * @returns {Array<Object>} Array of pinned messages
 */
export function getPinnedMessages(pinManager) {
  return pinManager.getPinnedMessages();
}

/**
 * Helper function to clear all pinned messages
 * @param {Object} pinManager - Pin manager instance
 */
export function clearAllPins(pinManager) {
  pinManager.clearAll();
}
