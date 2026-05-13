import { useState } from 'react'
import { Plus, Trash2, UserPlus } from 'lucide-react'
import { Input, Textarea, Select } from '../ui/FormFields'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'

export function DynamicForm({ fields = [], values = {}, onChange, errors = {} }) {
  const handleChange = (name, value) => {
    onChange?.({ ...values, [name]: value })
  }

  return (
    <div className="flex flex-col gap-5">
      {fields.map((field) => {
        if (field.type === 'members_list') {
          return (
            <MembersListField
              key={field.name}
              field={field}
              value={values[field.name] || []}
              onChange={(val) => handleChange(field.name, val)}
              error={errors[field.name]}
            />
          )
        }

        if (field.type === 'textarea') {
          return (
            <Textarea
              key={field.name}
              label={field.label}
              required={field.required}
              placeholder={field.placeholder}
              value={values[field.name] || ''}
              onChange={(e) => handleChange(field.name, e.target.value)}
              rows={4}
              error={errors[field.name]}
            />
          )
        }

        if (field.type === 'select') {
          return (
            <Select
              key={field.name}
              label={field.label}
              required={field.required}
              options={field.options || []}
              value={values[field.name] || ''}
              onChange={(e) => handleChange(field.name, e.target.value)}
              error={errors[field.name]}
            />
          )
        }

        // default: text
        return (
          <Input
            key={field.name}
            label={field.label}
            required={field.required}
            placeholder={field.placeholder}
            value={values[field.name] || ''}
            onChange={(e) => handleChange(field.name, e.target.value)}
            error={errors[field.name]}
          />
        )
      })}
    </div>
  )
}

function MembersListField({ field, value = [], onChange, error }) {
  const addMember = () => {
    const newMember = {}
    field.fields?.forEach((f) => { newMember[f.name] = '' })
    onChange([...value, newMember])
  }

  const removeMember = (index) => {
    onChange(value.filter((_, i) => i !== index))
  }

  const updateMember = (index, subField, val) => {
    const updated = value.map((member, i) =>
      i === index ? { ...member, [subField]: val } : member
    )
    onChange(updated)
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <label className="text-sm font-medium text-slate-700 dark:text-slate-300">
            {field.label}
            {field.required && <span className="text-red-500 text-xs ml-1">*</span>}
          </label>
          <Badge variant="indigo">{value.length} membre{value.length > 1 ? 's' : ''}</Badge>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={addMember}
          leftIcon={<UserPlus size={14} />}
        >
          Ajouter
        </Button>
      </div>

      {value.length === 0 ? (
        <div
          className="border-2 border-dashed border-slate-200 dark:border-slate-700 rounded-xl p-6 text-center cursor-pointer hover:border-indigo-300 dark:hover:border-indigo-600 transition-colors"
          onClick={addMember}
        >
          <Plus size={20} className="mx-auto text-slate-300 dark:text-slate-600 mb-2" />
          <p className="text-sm text-slate-400 dark:text-slate-500">Cliquez pour ajouter un membre</p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {value.map((member, index) => (
            <div key={index} className="card p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-600 text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  Membre {index + 1}
                </span>
                <button
                  onClick={() => removeMember(index)}
                  className="text-slate-300 hover:text-red-500 dark:text-slate-600 dark:hover:text-red-400 transition-colors"
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {field.fields?.map((subField) => (
                  <Input
                    key={subField.name}
                    label={subField.label}
                    placeholder={subField.placeholder}
                    value={member[subField.name] || ''}
                    onChange={(e) => updateMember(index, subField.name, e.target.value)}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      {error && <p className="text-xs text-red-500">{error}</p>}
    </div>
  )
}
