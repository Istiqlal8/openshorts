import React from 'react';
import SegmentedControl from './SegmentedControl';

const SCOPES = [{ value: false, label: 'Mine' }, { value: true, label: 'Everyone' }];

export default function ScopeToggle({ everyone, onChange }) {
  return <div className="w-52"><SegmentedControl size="sm" options={SCOPES} value={everyone} onChange={onChange} /></div>;
}
