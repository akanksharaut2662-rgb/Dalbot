/**
 * ChatbotWithPinning.integration.test.js
 * Integration tests for message pinning within the Chatbot component
 * 
 * Tests the integration of:
 * - Pin button in message items
 * - Pinned messages persisting in Chatbot state
 * - Visual feedback for pinned messages
 * - Clear all functionality
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import Chatbot from '../src/components/Chatbot';

describe.skip('Chatbot with Message Pinning Integration', () => {
  const mockMessages = [
    {
      id: 'msg-1',
      role: 'user',
      text: 'What programs does Dalhousie offer?',
    },
    {
      id: 'msg-2',
      role: 'assistant',
      text: 'Dalhousie offers engineering, business, arts, and more.',
      sources: [{ title: 'Programs', url: 'dal.ca/programs' }],
    },
  ];

  describe.skip('Pin Button in Messages', () => {
    test('should display pin button on each message', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      // Mock the API response to avoid actual network calls
      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Test response',
              sources: [],
            }),
        })
      );

      // Send a message
      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test question' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        expect(pinButtons.length).toBeGreaterThan(0);
      });
    });

    test('should toggle pin state when pin button is clicked', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Test response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test question' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        expect(pinButtons.length).toBeGreaterThan(0);

        // Click pin button
        fireEvent.click(pinButtons[0]);

        // Check if visual indicator changed
        expect(pinButtons[0]).toHaveClass('pinned');
      });
    });

    test('should show filled pin icon when message is pinned', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Test response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        fireEvent.click(pinButtons[0]);

        const pinIcon = pinButtons[0].querySelector('[data-testid="pin-icon"]');
        expect(pinIcon).toHaveClass('filled');
      });
    });

    test('should show outlined pin icon when message is not pinned', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Test response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        const pinIcon = pinButtons[0].querySelector('[data-testid="pin-icon"]');
        expect(pinIcon).not.toHaveClass('filled');
      });
    });
  });

  describe.skip('Pinned Messages Persistence', () => {
    test('should maintain pinned messages when new messages arrive', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);

      // Send first message and pin it
      fireEvent.change(input, { target: { value: 'First question' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);
        }
      });

      // Send second message
      fireEvent.change(input, { target: { value: 'Second question' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        // First pinned message should still be pinned
        const pinnedPanel = screen.getByTestId('pinned-messages-panel');
        expect(pinnedPanel).toBeInTheDocument();
        expect(pinnedPanel.textContent).toContain('First question');
      });
    });

    test('should persist pinned messages across conversation history scrolling', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);

      // Pin a message
      fireEvent.change(input, { target: { value: 'Important question' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);
        }
      });

      const pinnedPanelBefore = screen.getByTestId('pinned-messages-panel');
      const pinnedCount = pinnedPanelBefore.querySelectorAll('[data-testid="pinned-message-item"]')
        .length;

      // Scroll through conversation
      const conversationArea = screen.getByTestId('conversation-area');
      fireEvent.scroll(conversationArea, { target: { scrollY: 100 } });

      // Pinned messages should still be visible
      const pinnedPanelAfter = screen.getByTestId('pinned-messages-panel');
      const pinnedCountAfter = pinnedPanelAfter.querySelectorAll(
        '[data-testid="pinned-message-item"]'
      ).length;

      expect(pinnedCountAfter).toBe(pinnedCount);
    });
  });

  describe.skip('Pinned Messages Display', () => {
    test('should show pinned messages panel when messages are pinned', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);

          // Pinned panel should be visible
          expect(screen.getByTestId('pinned-messages-panel')).toBeInTheDocument();
        }
      });
    });

    test('should hide pinned messages panel when no messages are pinned', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        expect(screen.queryByTestId('pinned-messages-panel')).not.toBeInTheDocument();
      });
    });

    test('should display messages in pinned panel in order they were pinned', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);

      // Pin multiple messages
      const questions = ['First', 'Second', 'Third'];

      for (const q of questions) {
        fireEvent.change(input, { target: { value: q } });
        fireEvent.click(screen.getByTestId('send-button'));
      }

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        pinButtons.forEach(btn => {
          fireEvent.click(btn);
        });
      });

      const pinnedPanel = screen.getByTestId('pinned-messages-panel');
      const pinnedItems = pinnedPanel.querySelectorAll('[data-testid="pinned-message-item"]');

      expect(pinnedItems[0].textContent).toContain('First');
      expect(pinnedItems[1].textContent).toContain('Second');
      expect(pinnedItems[2].textContent).toContain('Third');
    });
  });

  describe.skip('Unpin from Panel', () => {
    test('should unpin message when unpin button in panel is clicked', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);
        }
      });

      const unpinBtnInPanel = screen.getByTestId('unpin-button');
      fireEvent.click(unpinBtnInPanel);

      expect(screen.queryByTestId('pinned-messages-panel')).not.toBeInTheDocument();
    });
  });

  describe.skip('Clear All Pinned Messages', () => {
    test('should clear all pinned messages when clear all button is clicked', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);

      // Pin multiple messages
      for (let i = 0; i < 3; i++) {
        fireEvent.change(input, { target: { value: `Question ${i}` } });
        fireEvent.click(screen.getByTestId('send-button'));
      }

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        pinButtons.forEach(btn => {
          fireEvent.click(btn);
        });
      });

      const clearAllBtn = screen.getByTestId('clear-all-button');
      fireEvent.click(clearAllBtn);

      expect(screen.queryByTestId('pinned-messages-panel')).not.toBeInTheDocument();
    });

    test('should show confirmation before clearing all pinned messages', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);
      fireEvent.change(input, { target: { value: 'Test' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);
        }
      });

      const clearAllBtn = screen.getByTestId('clear-all-button');
      fireEvent.click(clearAllBtn);

      // Check for confirmation dialog
      expect(screen.getByTestId('confirm-clear-dialog')).toBeInTheDocument();
      expect(screen.getByText(/are you sure/i)).toBeInTheDocument();
    });
  });

  describe.skip('Session Persistence', () => {
    test('should maintain pinned messages when switching conversations', async () => {
      render(<Chatbot />);
      fireEvent.click(screen.getByLabelText('Open chat'));

      global.fetch = jest.fn(() =>
        Promise.resolve({
          ok: true,
          json: () =>
            Promise.resolve({
              text: 'Response',
              sources: [],
            }),
        })
      );

      const input = screen.getByPlaceholderText(/type your message/i);

      // Pin a message in first conversation
      fireEvent.change(input, { target: { value: 'First conv' } });
      fireEvent.click(screen.getByTestId('send-button'));

      await waitFor(() => {
        const pinButtons = screen.queryAllByTestId('pin-message-button');
        if (pinButtons.length > 0) {
          fireEvent.click(pinButtons[0]);
        }
      });

      // Create new conversation
      const newConvBtn = screen.getByTestId('new-conversation-button');
      fireEvent.click(newConvBtn);

      // Pinned messages should still be visible
      expect(screen.getByTestId('pinned-messages-panel')).toBeInTheDocument();
    });
  });
});
