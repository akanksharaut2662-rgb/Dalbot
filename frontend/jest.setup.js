import "@testing-library/jest-dom";

// Mock scrollIntoView as JSDOM doesn't implement it
Element.prototype.scrollIntoView = jest.fn();
