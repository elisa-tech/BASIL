import { parseMappingTableName } from './commentMention'

describe('mapping comment context', () => {
  test('resolves a native direct mapping to the component UI context', () => {
    expect(parseMappingTableName('test_case_mapping_root')).toEqual({
      workItemType: 'test-case',
      parentType: 'api'
    })
  })

  test('preserves a nested mapping context', () => {
    expect(parseMappingTableName('test_case_mapping_sw_requirement')).toEqual({
      workItemType: 'test-case',
      parentType: 'sw-requirement'
    })
  })

  test('does not treat a work-item table as a mapping', () => {
    expect(parseMappingTableName('test_cases')).toBeNull()
  })
})
