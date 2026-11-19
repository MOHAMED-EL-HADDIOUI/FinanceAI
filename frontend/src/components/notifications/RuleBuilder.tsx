/**
 * RuleBuilder Component - Phase 2B Week 5
 * Visual rule builder for custom notification rules
 */
import React, { useState } from 'react';
import { useNotifications, NotificationRule } from '../../hooks/useNotifications';
import './RuleBuilder.css';

interface Condition {
  id: string;
  field: string;
  operator: string;
  value: string;
}

interface Action {
  id: string;
  type: string;
  value: string;
}

export const RuleBuilder: React.FC = () => {
  const { rules, createRule, updateRule, deleteRule } = useNotifications();
  
  // State
  const [isEditing, setIsEditing] = useState(false);
  const [editingRule, setEditingRule] = useState<NotificationRule | null>(null);
  const [ruleName, setRuleName] = useState('');
  const [ruleDescription, setRuleDescription] = useState('');
  const [conditions, setConditions] = useState<Condition[]>([]);
  const [actions, setActions] = useState<Action[]>([]);
  const [isSaving, setIsSaving] = useState(false);
  
  // ========================================================================
  // Handlers
  // ========================================================================
  
  const handleNewRule = () => {
    setIsEditing(true);
    setEditingRule(null);
    setRuleName('');
    setRuleDescription('');
    setConditions([{
      id: `cond-${Date.now()}`,
      field: 'type',
      operator: 'equals',
      value: 'document'
    }]);
    setActions([{
      id: `act-${Date.now()}`,
      type: 'priority',
      value: 'high'
    }]);
  };
  
  const handleEditRule = (rule: NotificationRule) => {
    setIsEditing(true);
    setEditingRule(rule);
    setRuleName(rule.name);
    setRuleDescription(rule.description || '');
    
    // Parse trigger to conditions
    const conds: Condition[] = Object.entries(rule.trigger).map(([field, value], idx) => ({
      id: `cond-${idx}`,
      field,
      operator: 'equals',
      value: String(value)
    }));
    setConditions(conds);
    
    // Parse actions
    const acts: Action[] = Object.entries(rule.actions).map(([type, value], idx) => ({
      id: `act-${idx}`,
      type,
      value: String(value)
    }));
    setActions(acts);
  };
  
  const handleCancel = () => {
    setIsEditing(false);
    setEditingRule(null);
  };
  
  const handleSave = async () => {
    if (!ruleName) {
      alert('Please enter a rule name');
      return;
    }
    
    setIsSaving(true);
    
    try {
      // Build trigger from conditions
      const trigger: Record<string, any> = {};
      conditions.forEach(cond => {
        trigger[cond.field] = cond.value;
      });
      
      // Build actions object
      const actionsObj: Record<string, any> = {};
      actions.forEach(act => {
        actionsObj[act.type] = act.value;
      });
      
      const ruleData = {
        name: ruleName,
        description: ruleDescription,
        trigger,
        actions: actionsObj,
        enabled: true
      };
      
      if (editingRule) {
        await updateRule(editingRule.id, ruleData);
      } else {
        await createRule(ruleData);
      }
      
      setIsEditing(false);
      setEditingRule(null);
    } catch (error) {
      console.error('Failed to save rule:', error);
      alert('Failed to save rule');
    } finally {
      setIsSaving(false);
    }
  };
  
  const handleDeleteRule = async (ruleId: string) => {
    if (!window.confirm('Delete this rule?')) return;
    
    try {
      await deleteRule(ruleId);
    } catch (error) {
      console.error('Failed to delete rule:', error);
    }
  };
  
  // ========================================================================
  // Condition Handlers
  // ========================================================================
  
  const addCondition = () => {
    setConditions([...conditions, {
      id: `cond-${Date.now()}`,
      field: 'type',
      operator: 'equals',
      value: 'document'
    }]);
  };
  
  const removeCondition = (id: string) => {
    setConditions(conditions.filter(c => c.id !== id));
  };
  
  const updateCondition = (id: string, updates: Partial<Condition>) => {
    setConditions(conditions.map(c => c.id === id ? { ...c, ...updates } : c));
  };
  
  // ========================================================================
  // Action Handlers
  // ========================================================================
  
  const addAction = () => {
    setActions([...actions, {
      id: `act-${Date.now()}`,
      type: 'priority',
      value: 'high'
    }]);
  };
  
  const removeAction = (id: string) => {
    setActions(actions.filter(a => a.id !== id));
  };
  
  const updateAction = (id: string, updates: Partial<Action>) => {
    setActions(actions.map(a => a.id === id ? { ...a, ...updates } : a));
  };
  
  // ========================================================================
  // Render
  // ========================================================================
  
  if (isEditing) {
    return (
      <div className="rule-builder">
        <div className="rule-builder-header">
          <h2>{editingRule ? 'Edit Rule' : 'Create New Rule'}</h2>
          <div className="header-actions">
            <button className="btn-secondary" onClick={handleCancel}>Cancel</button>
            <button className="btn-primary" onClick={handleSave} disabled={isSaving}>
              {isSaving ? 'Saving...' : 'Save Rule'}
            </button>
          </div>
        </div>
        
        <div className="rule-builder-content">
          {/* Basic Info */}
          <div className="builder-section">
            <h3>Rule Details</h3>
            <div className="form-group">
              <label>Rule Name *</label>
              <input
                type="text"
                value={ruleName}
                onChange={(e) => setRuleName(e.target.value)}
                placeholder="e.g., Marketing Updates"
              />
            </div>
            <div className="form-group">
              <label>Description</label>
              <textarea
                value={ruleDescription}
                onChange={(e) => setRuleDescription(e.target.value)}
                placeholder="What does this rule do?"
                rows={3}
              />
            </div>
          </div>
          
          {/* Conditions */}
          <div className="builder-section">
            <div className="section-header">
              <h3>When (Conditions)</h3>
              <button className="btn-small" onClick={addCondition}>+ Add Condition</button>
            </div>
            
            <div className="conditions-list">
              {conditions.map((cond, index) => (
                <div key={cond.id} className="condition-item">
                  <div className="condition-number">{index + 1}</div>
                  
                  <select
                    value={cond.field}
                    onChange={(e) => updateCondition(cond.id, { field: e.target.value })}
                  >
                    <option value="type">Type</option>
                    <option value="priority">Priority</option>
                    <option value="folder">Folder</option>
                    <option value="author">Author</option>
                  </select>
                  
                  <select
                    value={cond.operator}
                    onChange={(e) => updateCondition(cond.id, { operator: e.target.value })}
                  >
                    <option value="equals">equals</option>
                    <option value="not_equals">not equals</option>
                    <option value="contains">contains</option>
                  </select>
                  
                  <input
                    type="text"
                    value={cond.value}
                    onChange={(e) => updateCondition(cond.id, { value: e.target.value })}
                    placeholder="value"
                  />
                  
                  {conditions.length > 1 && (
                    <button
                      className="btn-icon-danger"
                      onClick={() => removeCondition(cond.id)}
                    >
                      <svg viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" />
                      </svg>
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
          
          {/* Actions */}
          <div className="builder-section">
            <div className="section-header">
              <h3>Then (Actions)</h3>
              <button className="btn-small" onClick={addAction}>+ Add Action</button>
            </div>
            
            <div className="actions-list">
              {actions.map((act, index) => (
                <div key={act.id} className="action-item">
                  <div className="action-number">{index + 1}</div>
                  
                  <select
                    value={act.type}
                    onChange={(e) => updateAction(act.id, { type: e.target.value })}
                  >
                    <option value="priority">Set Priority</option>
                    <option value="channel">Set Channel</option>
                    <option value="message_template">Message Template</option>
                  </select>
                  
                  {act.type === 'priority' && (
                    <select
                      value={act.value}
                      onChange={(e) => updateAction(act.id, { value: e.target.value })}
                    >
                      <option value="urgent">Urgent</option>
                      <option value="high">High</option>
                      <option value="normal">Normal</option>
                      <option value="low">Low</option>
                    </select>
                  )}
                  
                  {act.type === 'channel' && (
                    <select
                      value={act.value}
                      onChange={(e) => updateAction(act.id, { value: e.target.value })}
                    >
                      <option value="both">Web + Email</option>
                      <option value="web">Web Only</option>
                      <option value="email">Email Only</option>
                    </select>
                  )}
                  
                  {act.type === 'message_template' && (
                    <input
                      type="text"
                      value={act.value}
                      onChange={(e) => updateAction(act.id, { value: e.target.value })}
                      placeholder="Custom message template"
                    />
                  )}
                  
                  {actions.length > 1 && (
                    <button
                      className="btn-icon-danger"
                      onClick={() => removeAction(act.id)}
                    >
                      <svg viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" />
                      </svg>
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }
  
  // Rules List View
  return (
    <div className="rule-builder">
      <div className="rule-builder-header">
        <h2>Notification Rules</h2>
        <button className="btn-primary" onClick={handleNewRule}>
          <svg className="icon" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10 3a1 1 0 011 1v5h5a1 1 0 110 2h-5v5a1 1 0 11-2 0v-5H4a1 1 0 110-2h5V4a1 1 0 011-1z" clipRule="evenodd" />
          </svg>
          Create Rule
        </button>
      </div>
      
      <div className="rules-list">
        {rules.length === 0 ? (
          <div className="rules-empty">
            <svg className="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
            </svg>
            <h3>No custom rules yet</h3>
            <p>Create rules to customize your notification behavior</p>
            <button className="btn-primary" onClick={handleNewRule}>
              Create Your First Rule
            </button>
          </div>
        ) : (
          rules.map(rule => (
            <div key={rule.id} className="rule-card">
              <div className="rule-card-header">
                <div className="rule-title">
                  <h3>{rule.name}</h3>
                  <span className={`rule-status ${rule.enabled ? 'active' : 'inactive'}`}>
                    {rule.enabled ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <div className="rule-actions">
                  <button className="btn-icon" onClick={() => handleEditRule(rule)}>
                    <svg viewBox="0 0 20 20" fill="currentColor">
                      <path d="M13.586 3.586a2 2 0 112.828 2.828l-.793.793-2.828-2.828.793-.793zM11.379 5.793L3 14.172V17h2.828l8.38-8.379-2.83-2.828z" />
                    </svg>
                  </button>
                  <button className="btn-icon-danger" onClick={() => handleDeleteRule(rule.id)}>
                    <svg viewBox="0 0 20 20" fill="currentColor">
                      <path fillRule="evenodd" d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z" clipRule="evenodd" />
                    </svg>
                  </button>
                </div>
              </div>
              
              {rule.description && (
                <p className="rule-description">{rule.description}</p>
              )}
              
              <div className="rule-summary">
                <div className="summary-section">
                  <strong>When:</strong>
                  <span>{Object.keys(rule.trigger).length} conditions</span>
                </div>
                <div className="summary-section">
                  <strong>Then:</strong>
                  <span>{Object.keys(rule.actions).length} actions</span>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
