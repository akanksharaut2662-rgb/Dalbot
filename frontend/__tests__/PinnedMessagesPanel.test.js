/**
 * PinnedMessagesPanel.test.js
 * TDD tests for the Pinned Messages UI component
 * 
 * Tests cover:
 * - Visual highlighting of pinned messages
 * - Display in a separate section
 * - Interaction with pin/unpin buttons
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import PinnedMessagesPanel from '../src/components/PinnedMessagesPanel';

describe('PinnedMessagesPanel Component', () => {
  const mockMessages = [
    {
      id: 'msg-1',
      role: 'user',
      text: 'What are the admission requirements?',
      timestamp: new Date('2024-01-01T10:00:00'),
    },
    {
      id: 'msg-2',
      role: 'assistant',
      text: 'High school diploma or equivalent is required...',
      timestamp: new Date('2024-01-01T10:01:00'),
    },
  ];

  const mockHandlers = {
    onUnpin: jest.fn(),
    onClearAll: jest.fn(),
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Rendering', () => {
    test('should render the pinned messages panel', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      expect(screen.getByTestId('pinned-messages-panel')).toBeInTheDocument();
    });

    test('should show empty state when no messages are pinned', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={[]}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      expect(screen.getByTestId('empty-pinned-state')).toBeInTheDocument();
      expect(screen.getByText(/no pinned messages/i)).toBeInTheDocument();
    });

    test('should display correct number of pinned messages', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const pinnedItems = screen.getAllByTestId('pinned-message-item');
      expect(pinnedItems.length).toBe(2);
    });
  });

  describe('Message Display', () => {
    test('should display pinned message text correctly', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      expect(screen.getByText('What are the admission requirements?')).toBeInTheDocument();
      expect(screen.getByText('High school diploma or equivalent is required...')).toBeInTheDocument();
    });

    test('should display role badge for each message', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const roleBadges = screen.getAllByTestId('role-badge');
      expect(roleBadges.length).toBe(2);
      expect(screen.getByText('user')).toBeInTheDocument();
      expect(screen.getByText('assistant')).toBeInTheDocument();
    });

    test('should truncate long messages with ellipsis', () => {
      const longMessage = {
        id: 'msg-long',
        role: 'user',
        text: 'A'.repeat(500),
        timestamp: new Date(),
      };

      render(
        <PinnedMessagesPanel
          pinnedMessages={[longMessage]}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
          maxMessageLength={100}
        />
      );

      const text = screen.getByText((content, element) => {
        return element.tagName.toLowerCase() === 'p' && content.includes('A');
      });

      expect(text.textContent.length).toBeLessThanOrEqual(103);
    });
  });

  describe('Visual Highlighting', () => {
    test('should apply visual styling to pinned messages', () => {
      const { container } = render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const panelContainer = screen.getByTestId('pinned-messages-panel');
      expect(panelContainer).toHaveClass('pinned-panel-container');
    });

    test('should highlight pinned message items visually', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const pinnedItems = screen.getAllByTestId('pinned-message-item');
      pinnedItems.forEach(item => {
        expect(item).toHaveClass('pinned-message-highlight');
      });
    });

    test('should show pin icon to indicate messages are pinned', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const pinIcons = screen.getAllByTestId('pin-icon');
      expect(pinIcons.length).toBe(mockMessages.length);
    });

    test('should use different background colors for pinned messages', () => {
      const { container } = render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const pinnedItems = screen.getAllByTestId('pinned-message-item');
      pinnedItems.forEach(item => {
        const styles = window.getComputedStyle(item);
        expect(styles.backgroundColor).not.toBe('transparent');
      });
    });
  });

  describe('Unpin Button', () => {
    test('should display unpin button for each message', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const unpinButtons = screen.getAllByTestId('unpin-button');
      expect(unpinButtons.length).toBe(2);
    });

    test('should call onUnpin handler when unpin button is clicked', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const unpinButtons = screen.getAllByTestId('unpin-button');
      fireEvent.click(unpinButtons[0]);

      expect(mockHandlers.onUnpin).toHaveBeenCalledTimes(1);
    });

    test('should pass correct message ID to onUnpin handler', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const unpinButtons = screen.getAllByTestId('unpin-button');
      fireEvent.click(unpinButtons[1]);

      expect(mockHandlers.onUnpin).toHaveBeenCalledWith('msg-2');
    });
  });

  describe('Clear All Button', () => {
    test('should display clear all button when messages are pinned', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      expect(screen.getByTestId('clear-all-button')).toBeInTheDocument();
    });

    test('should not display clear all button when no messages are pinned', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={[]}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      expect(screen.queryByTestId('clear-all-button')).not.toBeInTheDocument();
    });

    test('should call onClearAll handler when clear all button is clicked', async () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const clearAllButton = screen.getByTestId('clear-all-button');
      fireEvent.click(clearAllButton);

      const confirmButton = await screen.findByRole('button', { name: /clear all/i });
      fireEvent.click(confirmButton);

      expect(mockHandlers.onClearAll).toHaveBeenCalledTimes(1);
    });
  });

  describe('Message Order', () => {
    test('should maintain order of pinned messages', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const pinnedItems = screen.getAllByTestId('pinned-message-item');
      const texts = pinnedItems.map(item => item.textContent);

      expect(texts[0]).toContain('What are the admission requirements?');
      expect(texts[1]).toContain('High school diploma or equivalent is required...');
    });
  });

  describe('Responsiveness', () => {
    test('should render correctly on small screens', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
          compact={true}
        />
      );

      const panel = screen.getByTestId('pinned-messages-panel');
      expect(panel).toHaveClass('compact-panel');
    });

    test('should be scrollable when many messages are pinned', () => {
      const manyMessages = Array.from({ length: 20 }, (_, i) => ({
        id: `msg-${i}`,
        role: i % 2 === 0 ? 'user' : 'assistant',
        text: `Message ${i}`,
        timestamp: new Date(),
      }));

      const { container } = render(
        <PinnedMessagesPanel
          pinnedMessages={manyMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
          maxHeight="300px"
        />
      );

      const scrollContainer = screen.getByTestId('pinned-messages-scroll-container');
      expect(scrollContainer).toHaveStyle('max-height: 300px');
      expect(scrollContainer).toHaveStyle('overflow-y: auto');
    });
  });

  describe('Accessibility', () => {
    test('should have proper ARIA labels for pinned panel', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const panel = screen.getByTestId('pinned-messages-panel');
      expect(panel).toHaveAttribute('role', 'region');
      expect(panel).toHaveAttribute('aria-label', expect.stringContaining('Pinned'));
    });

    test('should have descriptive aria-labels for buttons', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const unpinButtons = screen.getAllByTestId('unpin-button');
      unpinButtons.forEach((button, index) => {
        expect(button).toHaveAttribute('aria-label', expect.stringContaining('Unpin'));
      });
    });

    test('should support keyboard navigation', () => {
      render(
        <PinnedMessagesPanel
          pinnedMessages={mockMessages}
          onUnpin={mockHandlers.onUnpin}
          onClearAll={mockHandlers.onClearAll}
        />
      );

      const unpinButtons = screen.getAllByTestId('unpin-button');
      fireEvent.focus(unpinButtons[0]);
      expect(unpinButtons[0]).toHaveFocus();

      fireEvent.keyDown(unpinButtons[0], { key: 'Enter', code: 'Enter' });
      expect(mockHandlers.onUnpin).toHaveBeenCalled();
    });
  });
});
