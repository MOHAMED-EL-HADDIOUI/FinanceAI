# Advanced Search User Guide

Quick guide to mastering FinanceAI's powerful search features.

---

## Getting Started

### Accessing Search

1. Click **"Advanced Search"** in the sidebar
2. Or navigate to `/search`
3. You'll see the search interface with:
   - Search bar at top
   - Search mode selector
   - Filter panel on left
   - Results area on right

---

## Basic Search

### Simple Query

1. Type your query in the search bar
2. Press **Enter** or click the search icon
3. Results appear with relevance scores

**Example Queries**:
- `budget public 2024`
- `trésorerie générale`
- `public procurement procedures`

### Search Suggestions

- As you type, suggestions appear based on:
  - Popular searches
  - Your search history
  - Common queries
- Click a suggestion to search immediately

---

## Search Modes

Choose the right mode for your needs:

### 🔤 Keyword Mode
- **Best for**: Exact terms, specific phrases
- **Speed**: Fastest (~100ms)
- **Example**: Finding documents mentioning exact budget code

### 🧠 Semantic Mode
- **Best for**: Concepts, meaning-based search
- **Speed**: Slower (~300ms)
- **Example**: "What are the treasury management rules?" finds relevant docs even if they don't use those exact words

### ⚡ Hybrid Mode (Recommended)
- **Best for**: Most searches
- **Speed**: Medium (~250ms)
- **Combines**: 40% keyword + 60% semantic
- **Example**: Best overall results for general queries

---

## Advanced Filters

### Category Filter
Filter by document type:
- Trésorerie générale
- Dépenses publiques
- Marchés publics
- Budget de l'État
- Fiscalité
- And 8 more...

**Tip**: Select multiple categories to broaden results

### Language Filter
- 🇫🇷 Français
- 🇸🇦 العربية (Arabic)
- 🇬🇧 English

### Date Range
- **From**: Start date
- **To**: End date
- **Use Case**: Find recent documents or historical records

### Status Filter
- **Draft**: Work in progress
- **In Force**: Current active documents
- **Archived**: Historical records
- **Superseded**: Replaced by newer versions

### Advanced Options
- **Has Tables**: Only show documents with extracted tables
- **Min Confidence**: OCR quality threshold (0-100%)

### Using Multiple Filters

Filters combine with **AND** logic:
- Category = "Budget" + Language = "fr" + Status = "In Force"
- Shows: French budget documents currently in force

**Clear All**: Remove all filters with one click

---

## Understanding Results

### Result Card Components

Each result shows:
1. **Title**: Document name
2. **Metadata**: Category, language, date
3. **Relevance Score**: 0-100% match quality
4. **Preview**: First few lines of content
5. **Highlights**: Matched terms in yellow
6. **Matched Sections**: Number of relevant chunks

### Relevance Scores

Scores consider:
- **Query match** (40%): How well content matches your query
- **Recency** (25%): Newer documents score higher
- **Quality** (20%): Complete metadata, high OCR confidence
- **Popularity** (15%): Documents others found useful

### Clicking Results

- Click any result card to view full document
- Result position is tracked for analytics
- Helps improve future search results

---

## Saved Searches

### Creating a Saved Search

1. Perform a search with your desired query and filters
2. Click **"Save Search"** button (top right)
3. Enter:
   - **Name**: e.g., "Monthly Budget Reports"
   - **Description**: Optional details
   - **Add to Favorites**: Check for quick access
4. Click **"Save"**

### Using Saved Searches

1. Click **"Saved Searches"** tab
2. Your saved searches appear in two sections:
   - ⭐ **Favorites**: Starred searches
   - 📋 **All Searches**: Complete list
3. Click ▶ **Play** icon to execute
4. Results appear with original query and filters

### Managing Saved Searches

Click **⋮** menu for options:
- **Favorite/Unfavorite**: Toggle star status
- **Edit**: Change name or description
- **Create Alert**: Get notifications for new results
- **Delete**: Remove saved search

**Execution Count**: See how often you use each search

---

## Search Alerts

Stay informed when new documents match your saved searches.

### Creating an Alert

1. Open a saved search
2. Click **⋮** menu → **"Create alert"**
3. Choose frequency:
   - **Instant**: Notify immediately when new results appear
   - **Daily**: Digest at 9 AM every day
   - **Weekly**: Summary every Monday
4. Click **"Create"**

### Managing Alerts

- **Active alerts** show with 🔔 bell icon
- **Disable**: Click **⋮** menu → **"Disable alert"**
- **Re-enable**: Create alert again with new frequency

### Alert Notifications

You'll receive emails with:
- Number of new matching documents
- Quick links to view results
- Option to adjust or disable alert

**Tip**: Use instant alerts for urgent monitoring, daily for regular updates

---

## Search Tips & Tricks

### Query Optimization

**✅ Good Queries**:
- `budget investment 2024`
- `treasury payment procedures`
- `marchés publics seuils`

**❌ Avoid**:
- Single common words (`the`, `and`)
- Very long sentences (>50 words)
- Special characters unless meaningful

### Using Filters Effectively

1. **Start broad, filter narrow**: Search first, then add filters
2. **Common combinations**:
   - Category + Date Range (recent category docs)
   - Language + Status (active docs in specific language)
   - Has Tables + Category (data-rich category docs)

### Semantic Search Power

Semantic mode understands:
- **Synonyms**: "purchase" finds "procurement"
- **Concepts**: "compliance" finds regulations, rules, requirements
- **Related terms**: "budget execution" finds spending, payment, treasury

**Example**:
- Query: "What are the rules for public spending?"
- Finds documents about: dépenses publiques, exécution budgétaire, ordonnancement

### Keyboard Shortcuts

- **Enter**: Execute search
- **Escape**: Clear search bar
- **↑/↓**: Navigate suggestions
- **Tab**: Focus next filter

---

## Common Use Cases

### Finding Recent Documents

1. Enter general query: `budget`
2. Set Date Range: **From** = 1 month ago
3. Sort by: Date (newest first)

### Monitoring Category Updates

1. Search with category filter
2. Save search: "New Treasury Documents"
3. Create alert: **Daily** frequency
4. Receive daily email with new matches

### Finding Data Tables

1. Enter query related to data
2. Enable filter: **Has Tables** = true
3. Results show only documents with extracted tables

### Cross-Language Search

Works automatically with semantic search:
- Query in English finds relevant French/Arabic docs
- Query in French finds relevant English docs
- Relevance scores account for translation quality

### Research Deep-Dive

1. Start with broad semantic search
2. Review top results
3. Note common categories/terms
4. Refine with specific filters
5. Save refined search for future use

---

## Troubleshooting

### No Results Found

**Try**:
1. Check spelling
2. Remove some filters
3. Switch to **Semantic** or **Hybrid** mode
4. Use fewer keywords (2-3 is optimal)
5. Try synonyms or related terms

### Results Not Relevant

**Try**:
1. Switch to **Keyword** mode for exact matching
2. Add category filter to narrow scope
3. Use quotes for exact phrases: `"budget exécution"`
4. Add more specific terms to query

### Slow Search

**Possible causes**:
- First search after system start (index loading)
- Very broad query with no filters
- Network latency

**Solutions**:
- Subsequent searches will be faster
- Add filters to narrow scope
- Check internet connection

### Saved Search Not Working

**Check**:
1. Query hasn't been modified
2. Filters are still applicable
3. Documents matching criteria exist
4. Alert frequency settings

---

## Best Practices

### For Regular Users

1. **Save frequent searches**: Don't type the same query daily
2. **Use favorites**: Star your top 3-5 searches
3. **Set up alerts**: For categories you monitor
4. **Start with hybrid mode**: Best overall results
5. **Filter progressively**: Add filters one at a time

### For Power Users

1. **Create search library**: 10-15 saved searches covering all needs
2. **Organize with names**: Clear, descriptive names
3. **Use instant alerts**: For time-sensitive monitoring
4. **Review analytics**: Check popular queries for optimization
5. **Combine modes**: Keyword for exact, semantic for exploration

### For Administrators

1. **Monitor zero-result queries**: Identify content gaps
2. **Track popular searches**: Understand user needs
3. **Review click patterns**: Improve ranking algorithm
4. **Check alert engagement**: Optimize notification frequency
5. **Analyze search trends**: Inform content strategy

---

## Performance Tips

### Faster Searches

- **Use keyword mode** for speed-critical searches
- **Add filters early** to narrow scope
- **Avoid wildcards** (*) unless necessary
- **Keep queries under 10 words**

### Better Results

- **Use natural language** with semantic search
- **Include context**: Not just keywords, but intent
- **Try multiple modes**: Compare keyword vs semantic
- **Refine with filters**: After seeing initial results

---

## Support

### Getting Help

**Documentation**:
- This User Guide
- Phase 1C Complete Documentation
- API Documentation (developers)

**Contact**:
- **Email**: support@financeai.com
- **In-App**: Help icon in top right
- **Response Time**: Within 24 hours

### Feedback

We love feedback! Tell us:
- Features you want
- Bugs you've found
- Search quality issues
- UX improvements

**Submit Feedback**:
- In-app feedback form
- Email: feedback@financeai.com
- GitHub Issues (for bugs)

---

## Quick Reference

| Action | Steps |
|--------|-------|
| **Basic search** | Type query → Press Enter |
| **Add filter** | Click filter panel → Select options |
| **Change mode** | Click Keyword/Semantic/Hybrid button |
| **Save search** | After search → Click "Save Search" |
| **Create alert** | Saved search → ⋮ menu → "Create alert" |
| **Execute saved** | Saved Searches tab → Click ▶ Play |
| **Clear filters** | Click "Clear all" in filter panel |
| **View document** | Click result card |

---

## Glossary

- **Keyword Search**: Exact word matching using PostgreSQL FTS
- **Semantic Search**: Meaning-based matching using vector embeddings
- **Hybrid Search**: Combined keyword + semantic (40/60 split)
- **Relevance Score**: 0-100% match quality (multi-factor algorithm)
- **Saved Search**: Stored query with filters, executable anytime
- **Alert**: Notification when new results match saved search
- **Filter**: Criteria to narrow search results
- **Query**: Your search text input
- **Result**: Document matching your search
- **Highlight**: Matched query terms in yellow

---

**Last Updated**: November 15, 2026  
**Version**: 1.0 (Phase 1C Launch)  
**Next Update**: December 2026 (Phase 2A Integration)
