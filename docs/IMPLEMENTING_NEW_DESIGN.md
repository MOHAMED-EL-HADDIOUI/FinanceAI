# Implementing the New Design System

## Quick Start Guide

### 1. Import the New Components

```typescript
// Before
<button className="btn-primary">Submit</button>

// After
import { Button } from '@/components/ui';
<Button variant="primary">Submit</Button>
```

### 2. Use Design Tokens

```css
/* Before */
.my-element {
  color: #0F2040;
  padding: 16px;
  border-radius: 14px;
}

/* After */
.my-element {
  color: var(--brand-primary);
  padding: var(--space-4);
  border-radius: var(--radius-lg);
}
```

### 3. Component Examples

#### Button Component

```tsx
import { Button } from '@/components/ui';

// Primary action
<Button variant="primary" size="lg">
  Get Started
</Button>

// With icon
<Button 
  variant="secondary" 
  icon={<SearchIcon />}
  iconPosition="left"
>
  Search
</Button>

// Loading state
<Button 
  variant="primary"
  loading={isLoading}
  disabled={isLoading}
>
  {isLoading ? 'Saving...' : 'Save Changes'}
</Button>

// Ghost button
<Button variant="ghost" size="sm">
  Cancel
</Button>

// Danger action
<Button variant="danger">
  Delete Account
</Button>

// Full width
<Button variant="primary" fullWidth>
  Continue
</Button>
```

#### Card Component

```tsx
import { 
  Card, 
  CardHeader, 
  CardTitle, 
  CardDescription,
  CardContent,
  CardFooter 
} from '@/components/ui';

// Basic card
<Card>
  <CardHeader>
    <CardTitle>Quick Stats</CardTitle>
    <CardDescription>
      Your performance overview
    </CardDescription>
  </CardHeader>
  <CardContent>
    <div>1,234 queries processed</div>
    <div>89% success rate</div>
  </CardContent>
  <CardFooter>
    <Button variant="ghost" size="sm">View Details</Button>
  </CardFooter>
</Card>

// Hoverable card
<Card variant="elevated" hoverable>
  <h3>Feature Title</h3>
  <p>Feature description...</p>
</Card>

// Clickable card
<Card clickable onClick={handleClick}>
  <h3>Click me!</h3>
</Card>

// Glass card
<Card variant="glass">
  <p>Modern glassmorphism effect</p>
</Card>

// Different padding
<Card padding="xl">
  <p>Extra spacious</p>
</Card>
```

#### Input Component

```tsx
import { Input, Textarea } from '@/components/ui';

// Basic input with label
<Input
  label="Email Address"
  type="email"
  placeholder="you@example.com"
  required
/>

// With helper text
<Input
  label="Username"
  helperText="Must be 3-20 characters"
  minLength={3}
  maxLength={20}
/>

// With error
<Input
  label="Password"
  type="password"
  error={errors.password}
  value={password}
  onChange={(e) => setPassword(e.target.value)}
/>

// With left icon
<Input
  label="Search"
  placeholder="Search documents..."
  leftIcon={<SearchIcon />}
/>

// With right icon
<Input
  type="password"
  label="Password"
  rightIcon={<EyeIcon />}
/>

// Textarea
<Textarea
  label="Message"
  placeholder="Type your message..."
  rows={6}
  helperText="Maximum 500 characters"
/>

// Full width
<Input label="Full Name" fullWidth />
```

---

## Migration Strategy

### Phase 1: Update Global Styles (✅ Complete)

1. Import design system in `globals.css`
2. Keep legacy classes for backward compatibility
3. Test existing pages still work

### Phase 2: Component Migration (In Progress)

**Priority 1: High-traffic pages**
- Homepage (/)
- Login (/login)
- Dashboard (/dashboard)

**Priority 2: Feature pages**
- Documents (/documents)
- Analytics (/analytics)
- Search (/search)

**Priority 3: Settings & Admin**
- Profile (/profile)
- Admin panel (/admin)
- About (/about)

### Phase 3: Remove Legacy Code

After all pages are migrated:
1. Remove legacy class compatibility
2. Clean up old component files
3. Update documentation

---

## Page-by-Page Migration Guide

### Homepage Migration

**Before:**
```tsx
<div className="card">
  <h1>FinanceAI</h1>
  <p>Public Finance Knowledge</p>
  <button className="btn-primary">Get Started</button>
</div>
```

**After:**
```tsx
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter, Button } from '@/components/ui';

<Card variant="elevated" padding="xl">
  <CardHeader>
    <CardTitle>FinanceAI</CardTitle>
    <CardDescription>
      Public Finance Knowledge
    </CardDescription>
  </CardHeader>
  <CardContent>
    {/* Content */}
  </CardContent>
  <CardFooter>
    <Button variant="primary" size="lg">
      Get Started
    </Button>
  </CardFooter>
</Card>
```

---

### Login Page Migration

**Before:**
```tsx
<section className="card">
  <label htmlFor="email">Email</label>
  <input 
    id="email" 
    type="email" 
    value={email} 
    onChange={e => setEmail(e.target.value)} 
  />
  <label htmlFor="pw">Password</label>
  <input 
    id="pw" 
    type="password" 
    value={password} 
    onChange={e => setPassword(e.target.value)} 
  />
  <button className="btn-primary" onClick={doLogin}>
    Login
  </button>
</section>
```

**After:**
```tsx
import { Card, CardHeader, CardTitle, CardDescription, CardContent, Input, Button } from '@/components/ui';

<Card variant="elevated" padding="lg">
  <CardHeader>
    <CardTitle>Welcome Back</CardTitle>
    <CardDescription>
      Sign in to your account
    </CardDescription>
  </CardHeader>
  <CardContent>
    <Input
      label="Email Address"
      type="email"
      placeholder="you@example.com"
      value={email}
      onChange={e => setEmail(e.target.value)}
      leftIcon={<MailIcon />}
      required
      fullWidth
    />
    
    <div style={{ marginTop: 'var(--space-4)' }}>
      <Input
        label="Password"
        type="password"
        placeholder="Enter your password"
        value={password}
        onChange={e => setPassword(e.target.value)}
        leftIcon={<LockIcon />}
        required
        fullWidth
      />
    </div>
    
    <div style={{ marginTop: 'var(--space-6)' }}>
      <Button
        variant="primary"
        size="lg"
        onClick={doLogin}
        loading={isLoading}
        fullWidth
      >
        Sign In
      </Button>
    </div>
  </CardContent>
</Card>
```

---

## Design Token Reference

### Most Common Tokens

```css
/* Spacing (use these instead of px values) */
--space-2: 8px    /* Small gaps */
--space-3: 12px   /* Input padding */
--space-4: 16px   /* Standard spacing */
--space-6: 24px   /* Section spacing */
--space-8: 32px   /* Large spacing */

/* Colors (use these instead of hex codes) */
--brand-primary        /* Main actions */
--brand-secondary      /* Secondary actions */
--text-primary         /* Body text */
--text-secondary       /* Muted text */
--surface-raised       /* Card backgrounds */
--border-default       /* Borders */

/* Border Radius */
--radius-base: 8px    /* Small elements */
--radius-lg: 16px     /* Buttons, inputs */
--radius-xl: 24px     /* Cards */

/* Typography */
--text-sm: 14px       /* Small text */
--text-base: 16px     /* Body text */
--text-lg: 18px       /* Large text */
--text-2xl: 24px      /* Headings */
--text-4xl: 36px      /* Large headings */

/* Shadows */
--shadow-sm           /* Subtle elevation */
--shadow-md           /* Standard cards */
--shadow-lg           /* Popovers */
--shadow-xl           /* Modals */
```

---

## Common Patterns

### Loading State

```tsx
import { Card } from '@/components/ui';

{isLoading ? (
  <div className="skeleton">
    <div />
    <div />
    <div />
  </div>
) : (
  <Card>
    {/* Content */}
  </Card>
)}
```

### Error State

```tsx
import { Card, Button } from '@/components/ui';

{error && (
  <Card variant="outlined" padding="lg">
    <div style={{ 
      display: 'flex', 
      alignItems: 'center', 
      gap: 'var(--space-3)',
      color: 'var(--error)'
    }}>
      <span style={{ fontSize: 'var(--text-2xl)' }}>⚠️</span>
      <div>
        <h3 style={{ margin: 0 }}>Something went wrong</h3>
        <p style={{ 
          margin: 'var(--space-2) 0 0',
          color: 'var(--text-secondary)' 
        }}>
          {error.message}
        </p>
      </div>
    </div>
    <div style={{ marginTop: 'var(--space-4)' }}>
      <Button variant="primary" onClick={retry}>
        Try Again
      </Button>
    </div>
  </Card>
)}
```

### Empty State

```tsx
import { Card, Button } from '@/components/ui';

{items.length === 0 && (
  <Card 
    variant="outlined" 
    padding="xl"
    style={{ textAlign: 'center' }}
  >
    <div style={{ fontSize: 'var(--text-6xl)', marginBottom: 'var(--space-4)' }}>
      🔍
    </div>
    <h3 style={{ margin: 0 }}>No results found</h3>
    <p style={{ 
      marginTop: 'var(--space-2)',
      color: 'var(--text-secondary)' 
    }}>
      Try adjusting your search or browse suggestions
    </p>
    <div style={{ marginTop: 'var(--space-6)' }}>
      <Button variant="ghost" onClick={clearFilters}>
        Clear Filters
      </Button>
    </div>
  </Card>
)}
```

### Success Message

```tsx
import { Card } from '@/components/ui';

{showSuccess && (
  <Card 
    variant="outlined"
    padding="md"
    style={{ 
      borderColor: 'var(--success)',
      backgroundColor: 'var(--success-light)'
    }}
  >
    <div style={{ 
      display: 'flex', 
      alignItems: 'center', 
      gap: 'var(--space-3)',
      color: 'var(--success-dark)'
    }}>
      <span style={{ fontSize: 'var(--text-xl)' }}>✓</span>
      <p style={{ margin: 0, fontWeight: 'var(--font-medium)' }}>
        Changes saved successfully!
      </p>
    </div>
  </Card>
)}
```

---

## Accessibility Checklist

When implementing new components, ensure:

- [ ] All interactive elements have `:focus-visible` styles
- [ ] Color contrast meets WCAG AA (4.5:1 for text)
- [ ] Labels are associated with inputs
- [ ] Error messages have `role="alert"`
- [ ] Loading states have `aria-busy`
- [ ] Buttons have descriptive text or `aria-label`
- [ ] Icons are `aria-hidden="true"`
- [ ] Keyboard navigation works
- [ ] Screen reader announcements are clear

---

## Testing Checklist

Before merging UI changes:

- [ ] Test in Chrome
- [ ] Test in Firefox
- [ ] Test in Safari
- [ ] Test on mobile (< 768px)
- [ ] Test on tablet (768px - 1024px)
- [ ] Test on desktop (> 1024px)
- [ ] Test dark mode
- [ ] Test with reduced motion
- [ ] Test with keyboard only
- [ ] Test with screen reader (NVDA/JAWS/VoiceOver)
- [ ] Test all button states (hover, focus, active, disabled, loading)
- [ ] Test all form states (valid, invalid, disabled)
- [ ] Test empty states
- [ ] Test error states
- [ ] Test loading states

---

## Performance Tips

### 1. Use CSS Modules
```tsx
// Button.module.css is loaded only when Button is used
import styles from './Button.module.css';
```

### 2. Lazy Load Icons
```tsx
// Load icons only when needed
const SearchIcon = lazy(() => import('@/icons/SearchIcon'));
```

### 3. Optimize Images
```tsx
// Use Next.js Image component
import Image from 'next/image';

<Image 
  src="/logo.svg" 
  alt="FinanceAI" 
  width={36} 
  height={36}
  priority // For above-fold images
/>
```

### 4. Minimize Rerenders
```tsx
// Memoize expensive components
const ExpensiveCard = React.memo(({ data }) => {
  return <Card>{/* Complex render */}</Card>;
});
```

---

## Troubleshooting

### Issue: Styles not applying

**Solution:** Ensure design-system.css is imported in globals.css

```css
/* At top of globals.css */
@import '../styles/design-system.css';
```

### Issue: Dark mode not working

**Solution:** Verify ThemeProvider wraps your app

```tsx
// layout.tsx
<ThemeProvider>
  {children}
</ThemeProvider>
```

### Issue: CSS Module styles not working

**Solution:** Check the import path and className usage

```tsx
// Correct
import styles from './Button.module.css';
<button className={styles.button}>Click</button>

// Incorrect
import './Button.module.css';
<button className="button">Click</button>
```

### Issue: TypeScript errors with components

**Solution:** Ensure types are exported and imported

```tsx
import { Button, type ButtonProps } from '@/components/ui';

const MyButton: React.FC<ButtonProps> = (props) => {
  return <Button {...props} />;
};
```

---

## Getting Help

- **Design System Docs:** `/docs/UI_UX_REDESIGN_SUMMARY.md`
- **Component Examples:** Check `/src/components/ui/*.tsx`
- **Token Reference:** `/src/styles/design-system.css`
- **Questions:** Ask in #design-system channel

---

## Contributing

When adding new components:

1. Follow existing component structure
2. Include TypeScript types
3. Add JSDoc comments
4. Support all variants/sizes
5. Include hover/focus/disabled states
6. Support dark mode
7. Test accessibility
8. Add to `/components/ui/index.ts`
9. Update this guide

---

**Happy Building! 🎨✨**
